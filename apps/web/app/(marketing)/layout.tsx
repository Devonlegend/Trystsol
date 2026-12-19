import { Header } from "@/components/Header";
import { SiteFooter } from "@/components/SiteFooter";

export default function MarketingLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen flex-col">
      <Header variant="marketing" />
      <main className="flex-1">{children}</main>
      <SiteFooter variant="marketing" />
    </div>
  );
}
