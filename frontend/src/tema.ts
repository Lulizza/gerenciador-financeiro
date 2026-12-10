import { useCallback, useEffect, useState, useSyncExternalStore } from "react";

export type Tema = "escuro" | "claro";

const CHAVE = "fluxo-theme"; // valores "dark" | "light", como no protótipo

function temaInicial(): Tema {
  try {
    const salvo = localStorage.getItem(CHAVE);
    if (salvo === "dark") return "escuro";
    if (salvo === "light") return "claro";
  } catch {
    // localStorage bloqueado: segue o sistema
  }
  return window.matchMedia?.("(prefers-color-scheme: light)").matches ? "claro" : "escuro";
}

/** Tema salvo no aparelho; na primeira visita, o do sistema. */
export function useTema(): [Tema, () => void] {
  const [tema, setTema] = useState<Tema>(temaInicial);

  useEffect(() => {
    const raiz = document.documentElement;
    raiz.dataset.tema = tema;
    const cor = getComputedStyle(raiz).getPropertyValue("--side").trim();
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", cor || "#110E17");
  }, [tema]);

  const alternar = useCallback(() => {
    setTema((t) => {
      const novo = t === "escuro" ? "claro" : "escuro";
      try {
        localStorage.setItem(CHAVE, novo === "escuro" ? "dark" : "light");
      } catch {
        // sem persistência, mas a troca funciona
      }
      return novo;
    });
  }, []);

  return [tema, alternar];
}

const CONSULTA_CELULAR = "(max-width: 767.98px)";

/** Abaixo de 768 px o layout é o de celular (uma tela própria, não a de computador encolhida). */
export function useCelular(): boolean {
  return useSyncExternalStore(
    (avisar) => {
      const mq = window.matchMedia(CONSULTA_CELULAR);
      mq.addEventListener("change", avisar);
      return () => mq.removeEventListener("change", avisar);
    },
    () => window.matchMedia(CONSULTA_CELULAR).matches,
  );
}
