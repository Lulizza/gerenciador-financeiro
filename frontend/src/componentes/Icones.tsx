// Ícones SVG de traço (sem emoji), iguais aos dos protótipos.

interface Props {
  tamanho?: number;
  espessura?: number;
}

function Svg({
  tamanho = 18,
  espessura = 2,
  children,
}: Props & { children: React.ReactNode }) {
  return (
    <svg
      width={tamanho}
      height={tamanho}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={espessura}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  );
}

export const IconeLogo = (p: Props) => (
  <Svg espessura={2.2} {...p}>
    <path d="M4 19V9M10 19V5M16 19v-7M22 19H2" />
  </Svg>
);

export const IconeSol = (p: Props) => (
  <Svg {...p}>
    <circle cx="12" cy="12" r="4" />
    <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
  </Svg>
);

export const IconeLua = (p: Props) => (
  <Svg {...p}>
    <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />
  </Svg>
);

export const IconeEnviar = (p: Props) => (
  <Svg espessura={2.2} {...p}>
    <path d="M12 16V4M6 10l6-6 6 6M4 20h16" />
  </Svg>
);

export const IconeAnterior = (p: Props) => (
  <Svg {...p}>
    <path d="M15 6l-6 6 6 6" />
  </Svg>
);

export const IconeProximo = (p: Props) => (
  <Svg {...p}>
    <path d="M9 6l6 6-6 6" />
  </Svg>
);

export const IconeFechar = (p: Props) => (
  <Svg {...p}>
    <path d="M6 6l12 12M18 6L6 18" />
  </Svg>
);

export const IconeArquivo = (p: Props) => (
  <Svg tamanho={28} {...p}>
    <path d="M14 3H6v18h12V7z" />
    <path d="M14 3v4h4M12 17v-6M9 14l3-3 3 3" />
  </Svg>
);

export const IconeSeta = (p: Props) => (
  <Svg tamanho={12} {...p}>
    <path d="M6 9l6 6 6-6" />
  </Svg>
);
