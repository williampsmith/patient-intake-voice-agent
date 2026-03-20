import json
import logging

from livekit.agents import Agent, RunContext, function_tool

from agent.prompts.system_prompt import SYSTEM_PROMPT
from agent.tools.patient_lookup import do_lookup_patient
from agent.tools.insurance import do_verify_insurance
from agent.tools.scheduling import do_check_availability, do_book_appointment
from agent.tools.knowledge import do_search_knowledge
from agent.tools.messaging import do_send_confirmation
from agent.tools.transfer import do_transfer_to_human

logger = logging.getLogger("intake-agent")


class IntakeAgent(Agent):
    def __init__(self, job_context=None) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)
        self.job_context = job_context
        self._collected_data: dict = {}

    @function_tool
    async def lookup_patient(
        self,
        context: RunContext,
        first_name: str,
        last_name: str,
        date_of_birth: str,
    ):
        """Look up a patient in the system by name and date of birth. Use this after collecting the patient's identity to check if they are a returning patient."""
        result = await do_lookup_patient(first_name, last_name, date_of_birth)
        if result:
            self._collected_data["patient_ehr_id"] = result["id"]
            return None, f"Found returning patient: {result['first_name']} {result['last_name']}. Let them know you found their record."
        return None, "No existing patient record found. This is a new patient — continue collecting their information."

    @function_tool
    async def verify_insurance(
        self,
        context: RunContext,
        provider_name: str,
        member_id: str,
        group_number: str,
    ):
        """Verify a patient's insurance eligibility. Use after collecting their insurance details."""
        result = await do_verify_insurance(provider_name, member_id, group_number)
        self._collected_data["insurance_provider"] = provider_name
        self._collected_data["insurance_verified"] = result["eligible"]
        if result["eligible"]:
            return None, f"Insurance verified. Plan type: {result['plan_type']}. Estimated copay: ${result['copay_estimate']}. Notes: {result['notes']}"
        return None, f"Insurance could not be verified. Notes: {result['notes']}. Let the patient know the front desk can help sort this out."

    @function_tool
    async def check_availability(
        self,
        context: RunContext,
        date_range_start: str,
        date_range_end: str,
        visit_type: str,
        provider_name: str = "",
    ):
        """Check available appointment slots. Parameters are ISO date strings (YYYY-MM-DD). provider_name is optional."""
        prov = provider_name if provider_name else None
        slots = await do_check_availability(
            date_range_start, date_range_end, visit_type, prov
        )
        if not slots:
            return None, "No available slots found in that date range. Ask the patient if they'd like to try different dates or a different provider."
        summaries = []
        for s in slots[:5]:
            summaries.append(f"- {s['provider']}: {s['datetime']} (ID: {s['slot_id']})")
        return None, f"Available slots:\n" + "\n".join(summaries) + "\n\nPresent 2-3 options conversationally. When they choose, use book_appointment with the slot_id."

    @function_tool
    async def book_appointment(
        self,
        context: RunContext,
        patient_id: str,
        slot_id: str,
        visit_type: str,
        notes: str = "",
    ):
        """Book an appointment for the patient. Use the slot_id from check_availability."""
        result = await do_book_appointment(patient_id, slot_id, visit_type, notes)
        self._collected_data["appointment_id"] = result["confirmation_number"]
        return None, f"Appointment booked! Confirmation number: {result['confirmation_number']}. Provider: {result['provider']}. Date/time: {result['datetime']}. Location: {result['location']}."

    @function_tool
    async def search_knowledge(
        self,
        context: RunContext,
        query: str,
        doc_type: str = "",
    ):
        """Search the clinic knowledge base for information about services, policies, procedures, or providers. doc_type can be: policy, faq, provider_info, procedure (or empty for all)."""
        dtype = doc_type if doc_type else None
        results = await do_search_knowledge(query, doc_type=dtype)
        if not results:
            return None, "No relevant information found in the knowledge base. Let the patient know and offer to connect them with staff."
        top = results[0]
        return None, f"From {top['source']}: {top['content']}"

    @function_tool
    async def send_confirmation(
        self,
        context: RunContext,
        patient_id: str,
        channel: str,
        appointment_details: str,
    ):
        """Send appointment confirmation to the patient via SMS or email. channel should be 'sms' or 'email'."""
        result = await do_send_confirmation(patient_id, channel, appointment_details)
        if result["sent"]:
            return None, f"Confirmation sent via {channel}. Let the patient know to check their {channel}."
        return None, "Failed to send confirmation. Apologize and let them know the front desk will follow up."

    @function_tool
    async def save_intake_progress(
        self,
        context: RunContext,
        fields_json: str,
    ):
        """Save collected intake data. Call this after each phase to avoid data loss. fields_json is a JSON string of the data collected so far."""
        try:
            fields = json.loads(fields_json)
            self._collected_data.update(fields)
        except json.JSONDecodeError:
            pass
        logger.info("Intake progress saved: %s", json.dumps(self._collected_data))
        return None, "Progress saved."

    @function_tool
    async def transfer_to_human(
        self,
        context: RunContext,
        reason: str,
        conversation_summary: str,
        data_collected_so_far: str,
    ):
        """Transfer the call to a human staff member. Use when the patient requests it or when you've failed to understand them multiple times. Include a summary of the conversation."""
        try:
            data = json.loads(data_collected_so_far)
        except (json.JSONDecodeError, TypeError):
            data = {"raw": data_collected_so_far}

        await do_transfer_to_human(reason, conversation_summary, data)

        if self.job_context:
            logger.info("Would transfer call in room %s", self.job_context.room.name)

        return None, "Transfer initiated. Let the patient know someone will be right with them and briefly summarize what you've discussed."
