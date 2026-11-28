import type { Metadata, Viewport } from "next";
import {
  Bricolage_Grotesque,
  IBM_Plex_Mono,
  Instrument_Sans,
} from "next/font/google";
import "./globals.css";

const display = Bricolage_Grotesque({
  subsets: ["latin"],
  variable: "--nd-font-display",
  display: "swap",
});

const body = Instrument_Sans({
  subsets: ["latin"],
  variable: "--nd-font-body",
  display: "swap",
});

const mono = IBM_Plex_Mono({
  subsets: ["latin"],
  variable: "--nd-font-mono",
  weight: ["400", "500", "600"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "NatoDark — Estúdio de Vídeos",
  description:
    "Estúdio pt-BR de vídeos dark/dramáticos para YouTube: roteiro, mídia automática, legendas e render local.",
};

export const viewport: Viewport = {
  themeColor: "#070708",
  colorScheme: "dark",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="pt-BR"
      className={`h-full antialiased dark ${display.variable} ${body.variable} ${mono.variable}`}
    >
      <body className="min-h-full">
        <a href="#conteudo" className="nd-skip">
          Ir para o conteúdo
        </a>
        {children}
      </body>
    </html>
  );
}
