import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Realtor AI Agent Dashboard',
  description: 'Real estate lead management and analytics dashboard powered by AI',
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
