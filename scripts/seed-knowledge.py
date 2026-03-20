"""Seed the knowledge base with sample clinic documents."""
import os
import httpx

API_URL = os.environ.get("API_URL", "http://localhost:8002")

DOCUMENTS = [
    ("knowledge/faqs/general-faq.txt", "faq"),
    ("knowledge/policies/cancellation-policy.txt", "policy"),
    ("knowledge/procedures/spinal-fusion.txt", "procedure"),
    ("knowledge/providers/doctors.txt", "provider_info"),
]


def main():
    for filepath, doc_type in DOCUMENTS:
        with open(filepath, "rb") as f:
            resp = httpx.post(
                f"{API_URL}/knowledge/upload",
                files={"file": (os.path.basename(filepath), f, "text/plain")},
                params={"doc_type": doc_type},
            )
            if resp.status_code == 200:
                data = resp.json()
                print(f"Indexed {filepath}: {data['chunks']} chunks")
            else:
                print(f"Failed to index {filepath}: {resp.status_code} {resp.text}")


if __name__ == "__main__":
    main()
