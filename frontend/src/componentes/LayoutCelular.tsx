import { useEffect, useRef } from "react";
import { ano, nomeMes, nomeMesCurto, plural, reais, textoDiferenca } from "../formato";
import { BarrasEntradas, LegendaSaidas, Rosca } from "./Graficos";
import { IconeAnterior, IconeEnviar, IconeProximo } from "./Icones";
import { BotaoTema, EstadoVazio, Logo } from "./LayoutComputador";
import { FiltroTipo, ListaLancamentos } from "./Lancamentos";
import type { Vista } from "./Painel";

/** Tela própria do celular (abaixo de 768 px), não a de computador encolhida. */
export function LayoutCelular(v: Vista) {
  const r = v.resumo;
  const chips = useRef<HTMLElement>(null);
  // Os botões de mês vão do mais antigo (esquerda) ao mais novo (direita).
  const cronologicos = [...v.meses].reverse();

  useEffect(() => {
    chips.current
      ?.querySelector('[aria-current="true"]')
      ?.scrollIntoView?.({ block: "nearest", inline: "center" });
  }, [v.anoMes]);

  return (
    <div className="celular">
      <header className="celular-topo">
        <div className="linha-topo">
          <Logo />
          <div>
            <button type="button" className="link-sair" onClick={v.sair}>
              Sair
            </button>
            <BotaoTema escuro={v.escuro} alternar={v.alternarTema} />
          </div>
        </div>

        {cronologicos.length > 0 && (
          <nav className="chips-meses" aria-label="Meses" ref={chips}>
            {cronologicos.map((m) => (
              <button
                type="button"
                key={m.ano_mes}
                aria-current={m.ano_mes === v.anoMes}
                onClick={() => v.irPara(m.ano_mes)}
              >
                {nomeMesCurto(m.ano_mes)} {ano(m.ano_mes).slice(2)}
              </button>
            ))}
          </nav>
        )}

        {r && (
          <>
            <div className="mes-celular">
              <button
                type="button"
                className="botao-icone no-escuro"
                aria-label="Mês anterior"
                disabled={!r.mes_anterior}
                onClick={() => r.mes_anterior && v.irPara(r.mes_anterior)}
              >
                <IconeAnterior />
              </button>
              <div>
                <h1 className="titulo">
                  {nomeMes(r.ano_mes)} {ano(r.ano_mes)}
                </h1>
                <small>{plural(r.entradas.qtd + r.saidas.qtd, "lançamento", "lançamentos")}</small>
              </div>
              <button
                type="button"
                className="botao-icone no-escuro"
                aria-label="Próximo mês"
                disabled={!r.mes_seguinte}
                onClick={() => r.mes_seguinte && v.irPara(r.mes_seguinte)}
              >
                <IconeProximo />
              </button>
            </div>

            <div className="saldo-celular">
              <span>Saldo do mês</span>
              <span className="titulo num">{reais(r.saldo)}</span>
              <small>
                {textoDiferenca(r.diferenca_mes_anterior, r.ano_mes, r.mes_anterior !== null)}
              </small>
            </div>

            <div className="totais-celular">
              <div>
                <span>Entradas</span>
                <span className="titulo num" style={{ color: "var(--inHead)" }}>
                  {reais(r.entradas.total)}
                </span>
              </div>
              <div>
                <span>Saídas</span>
                <span className="titulo num" style={{ color: "var(--outHead)" }}>
                  {reais(r.saidas.total)}
                </span>
              </div>
            </div>
          </>
        )}
      </header>

      <main>
        {v.meses.length === 0 ? (
          <EstadoVazio abrirEnvio={v.abrirEnvio} />
        ) : !r ? (
          <p className="vazio-texto" role="status">
            Carregando…
          </p>
        ) : (
          <>
            <section className="cartao">
              <h2>Saídas por categoria</h2>
              <div style={{ display: "flex", justifyContent: "center" }}>
                <Rosca categorias={r.saidas_por_categoria} tamanho={160} furo={104}>
                  <small>Maior gasto</small>
                  <span className="titulo" style={{ fontSize: 15, fontWeight: 600 }}>
                    {r.maior_gasto?.nome ?? "—"}
                  </span>
                </Rosca>
              </div>
              <LegendaSaidas categorias={r.saidas_por_categoria} />
            </section>

            <section className="cartao">
              <h2>Entradas por categoria</h2>
              <BarrasEntradas categorias={r.entradas_por_categoria} />
            </section>

            <section className="cartao">
              <h2>Lançamentos</h2>
              <FiltroTipo valor={v.filtro} aoMudar={v.mudarFiltro} />
              <ListaLancamentos
                lancamentos={v.lancamentos}
                categorias={v.categorias}
                aoCorrigir={v.corrigir}
              />
            </section>
          </>
        )}
      </main>

      <div className="barra-fixa">
        <button type="button" className="botao-principal" onClick={v.abrirEnvio}>
          <IconeEnviar />
          Enviar extrato
        </button>
      </div>
    </div>
  );
}
