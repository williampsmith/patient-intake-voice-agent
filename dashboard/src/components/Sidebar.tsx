"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/", label: "Overview" },
  { href: "/calls", label: "Call History" },
  { href: "/knowledge", label: "Knowledge Base" },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-56 bg-slate-900 text-white min-h-screen p-4 flex flex-col">
      <div className="text-lg font-bold pb-4 mb-4 border-b border-slate-700">
        Intake Monitor
      </div>
      <nav className="flex flex-col gap-1">
        {NAV_ITEMS.map((item) => {
          const isActive =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`px-3 py-2 rounded-md text-sm ${
                isActive
                  ? "bg-slate-700 text-white"
                  : "text-slate-400 hover:text-white hover:bg-slate-800"
              }`}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
      <div className="mt-auto pt-4 border-t border-slate-700 text-xs text-slate-500">
        <a
          href={process.env.NEXT_PUBLIC_LANGFUSE_URL || "#"}
          target="_blank"
          rel="noopener noreferrer"
          className="hover:text-slate-300"
        >
          Langfuse →
        </a>
        <div className="mt-1">LLM traces & cost</div>
      </div>
    </aside>
  );
}
