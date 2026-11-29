import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Fábrica em movimento — Agentes da edição",
  description:
    "Painel visual com os agentes que roteirizam, captam, validam, sincronizam e renderizam o vídeo.",
};

export default function AgentLayout({ children }: { children: ReactNode }) {
  return children;
}
