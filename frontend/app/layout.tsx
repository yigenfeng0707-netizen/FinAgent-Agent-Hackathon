import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'FinAgent — 金融投研多智能体助理',
  description: '昇腾 × AtomGit Agent Hackathon 参赛作品',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
