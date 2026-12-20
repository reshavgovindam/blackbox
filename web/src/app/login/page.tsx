import Link from "next/link";
import { redirect } from "next/navigation";
import { getAccount } from "@/lib/blackbox/identity";
import AuthForm from "./AuthForm";

export const dynamic = "force-dynamic";

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ mode?: string }>;
}) {
  if (await getAccount()) redirect("/workspace");
  const params = await searchParams;
  const enabled = process.env.BLACKBOX_ALLOW_REGISTRATION === "1";
  const registration = enabled && params.mode === "register";

  return (
    <main className="identity-screen">
      <header className="identity-brand">◈ BLACKBOX</header>
      <section className="identity-panel">
        <div>
          <p className="section-label">PRIVATE EXECUTION WORKSPACE</p>
          <h1>{registration ? "Establish" : "Enter"} <em>your workspace.</em></h1>
          <p>Investigate AI execution evidence within your authorized workspace.</p>
        </div>
        <div>
          <AuthForm key={String(registration)} registration={registration} />
          {enabled && (
            <Link className="identity-secondary"
              href={registration ? "/login" : "/login?mode=register"}>
              {registration ? "Already registered? Sign in" : "Create a workspace"}
            </Link>
          )}
        </div>
      </section>
    </main>
  );
}
