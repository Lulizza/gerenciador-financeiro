import { diaMes, reaisComSinal } from "../formato";
import type { Categoria, Lancamento, Tipo } from "../tipos";
import { corDaCategoria } from "./Graficos";
import { IconeSeta } from "./Icones";

export type Filtro = "todos" | Tipo;

const FILTROS: [Filtro, string][] = [
  ["todos", "Todos"],
  ["entrada", "Entradas"],
  ["saida", "Saídas"],
];

export function FiltroTipo({
  valor,
  aoMudar,
}: {
  valor: Filtro;
  aoMudar: (f: Filtro) => void;
}) {
  return (
    <div className="segmentado" role="group" aria-label="Filtrar lançamentos">
      {FILTROS.map(([id, rotulo]) => (
        <button key={id} type="button" aria-pressed={valor === id} onClick={() => aoMudar(id)}>
          {rotulo}
        </button>
      ))}
    </div>
  );
}

interface PropsLista {
  lancamentos: Lancamento[];
  categorias: Map<number, Categoria>;
  aoCorrigir: (lancamento: Lancamento, categoriaId: number) => void;
}

/**
 * Etiqueta da categoria com um <select> nativo transparente por cima: no celular
 * abre o seletor do sistema, e funciona com teclado e leitor de tela.
 */
function SeletorCategoria({
  lancamento,
  categorias,
  aoCorrigir,
}: {
  lancamento: Lancamento;
  categorias: Map<number, Categoria>;
  aoCorrigir: PropsLista["aoCorrigir"];
}) {
  const atual = categorias.get(lancamento.categoria_id);
  const opcoes = [...categorias.values()].filter((c) => c.tipo === lancamento.tipo);
  return (
    <span className="etiqueta-categoria">
      <span
        className="ponto"
        style={{ width: 8, height: 8, background: corDaCategoria(atual?.cor, lancamento.tipo) }}
      />
      <span>{atual?.nome ?? "Sem categoria"}</span>
      <span className="seta">
        <IconeSeta />
      </span>
      <select
        aria-label={`Categoria de ${lancamento.descricao}`}
        value={lancamento.categoria_id}
        onChange={(e) => aoCorrigir(lancamento, Number(e.target.value))}
      >
        {opcoes.map((c) => (
          <option key={c.id} value={c.id}>
            {c.nome}
          </option>
        ))}
      </select>
    </span>
  );
}

export function TabelaLancamentos({ lancamentos, categorias, aoCorrigir }: PropsLista) {
  if (!lancamentos.length) return <p className="vazio-texto">Nenhum lançamento aqui.</p>;
  return (
    <div className="tabela-rolagem">
      <table className="tabela">
        <thead>
          <tr>
            <th>Data</th>
            <th>Descrição</th>
            <th>Categoria</th>
            <th style={{ textAlign: "right" }}>Valor</th>
          </tr>
        </thead>
        <tbody>
          {lancamentos.map((l) => (
            <tr key={l.id}>
              <td className="data num">{diaMes(l.data)}</td>
              <td className="descricao" title={l.descricao}>
                {l.descricao}
              </td>
              <td>
                <SeletorCategoria lancamento={l} categorias={categorias} aoCorrigir={aoCorrigir} />
              </td>
              <td className={`valor num ${l.tipo}`}>{reaisComSinal(l.valor, l.tipo)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ListaLancamentos({ lancamentos, categorias, aoCorrigir }: PropsLista) {
  if (!lancamentos.length) return <p className="vazio-texto">Nenhum lançamento aqui.</p>;
  return (
    <ul className="lista-lancamentos">
      {lancamentos.map((l) => {
        const cat = categorias.get(l.categoria_id);
        return (
          <li key={l.id}>
            <span
              className="inicial"
              aria-hidden="true"
              style={{ background: corDaCategoria(cat?.cor, l.tipo) }}
            >
              {(cat?.nome ?? "?").charAt(0)}
            </span>
            <div className="meio">
              <span title={l.descricao}>{l.descricao}</span>
              <span className="linha-categoria">
                <SeletorCategoria lancamento={l} categorias={categorias} aoCorrigir={aoCorrigir} />
                <span className="num">{diaMes(l.data)}</span>
              </span>
            </div>
            <span className={`valor num ${l.tipo}`}>{reaisComSinal(l.valor, l.tipo)}</span>
          </li>
        );
      })}
    </ul>
  );
}
