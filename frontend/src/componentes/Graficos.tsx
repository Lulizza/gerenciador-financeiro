import { reais } from "../formato";
import type { CategoriaResumo } from "../tipos";

const COR_PADRAO = "#9A93A6";

/** Rosca das saídas (conic-gradient). As fatias seguem a ordem da lista, do maior para o menor. */
export function Rosca({
  categorias,
  tamanho,
  furo,
  children,
}: {
  categorias: CategoriaResumo[];
  tamanho: number;
  furo: number;
  children: React.ReactNode;
}) {
  const total = categorias.reduce((s, c) => s + Number(c.total), 0);
  let acumulado = 0;
  const fatias = categorias.map((c) => {
    const inicio = acumulado;
    acumulado += total ? (Number(c.total) / total) * 100 : 0;
    return `${c.cor ?? COR_PADRAO} ${inicio.toFixed(2)}% ${acumulado.toFixed(2)}%`;
  });
  const fundo = fatias.length ? `conic-gradient(${fatias.join(",")})` : "var(--track)";
  const descricao = categorias.length
    ? "Saídas por categoria: " +
      categorias.map((c) => `${c.nome} ${Math.round(c.porcentagem)}%`).join(", ")
    : "Sem saídas neste mês";

  return (
    <div
      className="rosca"
      role="img"
      aria-label={descricao}
      style={{ width: tamanho, height: tamanho, background: fundo }}
    >
      <div className="rosca-centro" style={{ width: furo, height: furo }}>
        {children}
      </div>
    </div>
  );
}

export function LegendaSaidas({ categorias }: { categorias: CategoriaResumo[] }) {
  if (!categorias.length) return <p className="vazio-texto">Nenhuma saída neste mês.</p>;
  return (
    <div className="legenda">
      {categorias.map((c) => (
        <div className="legenda-linha" key={c.categoria_id}>
          <span className="ponto" style={{ background: c.cor ?? COR_PADRAO }} />
          <span className="nome">{c.nome}</span>
          <span className="pct num">{Math.round(c.porcentagem)}%</span>
          <span className="valor num">{reais(c.total)}</span>
        </div>
      ))}
    </div>
  );
}

export function BarrasEntradas({ categorias }: { categorias: CategoriaResumo[] }) {
  if (!categorias.length) return <p className="vazio-texto">Nenhuma entrada neste mês.</p>;
  return (
    <div className="barras">
      {categorias.map((c) => (
        <div className="barra-linha" key={c.categoria_id}>
          <div className="barra-topo">
            <span>{c.nome}</span>
            <span className="num" style={{ fontWeight: 500 }}>
              {reais(c.total)}
            </span>
          </div>
          <div
            className="barra-trilho"
            role="meter"
            aria-label={`${c.nome}: ${Math.round(c.porcentagem)}% das entradas`}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(c.porcentagem)}
          >
            <div style={{ width: `${c.porcentagem}%` }} />
          </div>
        </div>
      ))}
    </div>
  );
}

export function corDaCategoria(cor: string | null | undefined, tipo: "entrada" | "saida"): string {
  return tipo === "entrada" ? "var(--in)" : (cor ?? COR_PADRAO);
}
