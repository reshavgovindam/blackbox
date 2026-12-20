import Link from "next/link";
import { requireWorkspace } from "@/lib/blackbox/identity";
import { signOut } from "@/app/workspace/actions";

const routes = [
  { href: "/", name: "Anatomy" },
  { href: "/archive", name: "Archive" },
  { href: "/lab", name: "Laboratory" },
  { href: "/evidence", name: "Evidence" },
  { href: "/policies", name: "Policies" },
  { href: "/vara", name: "Vara" },
];

export default async function SiteHeader({
  current,
}: {
  current: string;
}) {
  const { workspace } = await requireWorkspace();
  return (
    <header className="masthead shared-masthead">
      <Link href="/" className="wordmark">◈ BLACKBOX</Link>

      <nav className="site-links" aria-label="Main navigation">
        {routes.map((route) => (
          <Link
            key={route.href}
            href={route.href}
            aria-current={current === route.href ? "page" : undefined}
          >
            {route.name}
          </Link>
        ))}
      </nav>

      <div className="workspace-account">
        <Link href="/workspace">{workspace.name} · {workspace.role}</Link>
        <form action={signOut}><button type="submit">Sign out</button></form>
      </div>
    </header>
  );
}
