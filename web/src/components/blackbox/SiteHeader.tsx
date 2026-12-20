import Link from "next/link";

const routes = [
  { href: "/", name: "Anatomy" },
  { href: "/archive", name: "Archive" },
  { href: "/lab", name: "Laboratory" },
  { href: "/evidence", name: "Evidence" },
  { href: "/policies", name: "Policies" },
  { href: "/vara", name: "Vara" },
];

export default function SiteHeader({
  current,
}: {
  current: string;
}) {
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

      <span className="live-label">LOCAL DEVELOPMENT</span>
    </header>
  );
}
