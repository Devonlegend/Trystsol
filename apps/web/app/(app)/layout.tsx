import { Header } from "@/components/Header";
import { SiteFooter } from "@/components/SiteFooter";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col">
      <div className="border-b border-amber-600/[0.3] dark:border-amber-500/20 bg-amber-500/[0.06] px-4 py-2 text-center text-[11px] text-amber-800/80 dark:text-amber-200/80">
        Staging build. Registry records live on Solana Devnet; Mainnet pre-flight
        and token pages are read-only observations. Information only — not
        investment advice.
      </div>
      <Header variant="app" />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-10">{children}</main>
      <SiteFooter />
    </div>
  );
}
