import "./globals.css";

export const metadata = {
  title: "Babel Fish API Gateway",
  description: "Translate any REST API in real-time",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
