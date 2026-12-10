import { ano, nomeMes, nomeMesCurto, plural, reais, saldo, textoDiferenca } from "../formato";
import { BarrasEntradas, LegendaSaidas, Rosca } from "./Graficos";
import {
  IconeAnterior,
  IconeEnviar,
  IconeLogo,
  IconeLua,
  IconeProximo,
  IconeSol,
} from "./Icones";
import { FiltroTipo, TabelaLancamentos } from "./Lancamentos";
import type { Vista } from "./Painel";

export function Logo() {
  return (
    <div className="logo">
      <div className="logo-marca">
        <IconeLogo />
      </div>
      <span className="titulo logo-nome">Fluxo</span>
    </div>
  );
}

export function BotaoTema({ escuro, alternar }: { escuro: boolean; alternar: () => void }) {
  return (
    <button
      type="button"
      className="botao-icone no-escuro"
      aria-label={escuro ? "Mudar para tema claro" : "Mudar para tema escuro"}
      onClick={alternar}
    >
      {escuro ? <IconeSol /> : <IconeLua />}
    </button>
  );
}

export function EstadoVazio({ abrirEnvio }: { abrirEnvio: () => void }) {
  return (
    <section className="cartao estado-vazio">
      <h2 className="titulo">Nenhum extrato ainda</h2>
      <p>
        Envie o extrato do mês (OFX ou CSV do seu banco). O Fluxo separa entradas e saídas por
        categoria e cria uma página para cada mês.
      </p>
      <button type="button" className="botao-principal" onClick={abrirEnvio}>
        <IconeEnviar tamanho={16} />
        Enviar primeiro extrato
      </button>
    </section>
  );
}

function Lateral(v: Vista) {
  const maiorSaida = Math.max(1, ...v.meses.map((m) => Number(m.total_saidas)));
  const anos = [...new Set(v.meses.map((m) => ano(m.ano_mes)))];
  return (
    <aside className="lateral">
      <div className="lateral-topo">
        <Logo />
        <BotaoTema escuro={v.escuro} alternar={v.alternarTema} />
      </div>

      <button type="button" className="botao-principal no-escuro" onClick={v.abrirEnvio}>
        <IconeEnviar tamanho={16} />
        Enviar extrato
      </button>

      {anos.map((a) => (
        <nav className="lista-meses" key={a} aria-label={`Meses de ${a}`}>
          <div className="rotulo-secao">Meses · {a}</div>
          {v.meses
            .filter((m) => ano(m.ano_mes) === a)
            .map((m) => (
              <button
                type="button"
                key={m.ano_mes}
                className="item-mes"
                aria-current={m.ano_mes === v.anoMes}
                onClick={() => v.irPara(m.ano_mes)}
              >
                <span>
                  <strong>{nomeMes(m.ano_mes)}</strong>
                  <small>{plural(m.qtd_lancamentos, "lançamento", "lançamentos")}</small>
                </span>
                <span className="num">{saldo(m.saldo)}</span>
              </button>
            ))}
        </nav>
      ))}

      {v.meses.length > 0 && (
        <div className="saidas-por-mes">
          <div className="rotulo-secao">Saídas por mês</div>
          {v.meses.map((m) => (
            <div className="mini-barra" key={m.ano_mes}>
              <span>{nomeMesCurto(m.ano_mes)}</span>
              <div className="trilho">
                <div
                  className={m.ano_mes === v.anoMes ? "atual" : ""}
                  style={{ width: `${(Number(m.total_saidas) / maiorSaida) * 100}%` }}
                />
              </div>
              <span className="num">{reais(m.total_saidas).replace(",00", "")}</span>
            </div>
          ))}
        </div>
      )}

      <div className="lateral-rodape">
        <p>Cada extrato enviado vira uma página nova. Os meses anteriores ficam salvos aqui.</p>
        <div className="lateral-usuario">
          <span>{v.usuario.nome}</span>
          <button type="button" className="link-sair" onClick={v.sair}>
            Sair
          </button>
        </div>
      </div>
    </aside>
  );
}

export function LayoutComputador(v: Vista) {
  const r = v.resumo;
  return (
    <div className="computador">
      <Lateral {...v} />
      <main className="conteudo">
        {v.meses.length === 0 ? (
          <EstadoVazio abrirEnvio={v.abrirEnvio} />
        ) : !r ? (
          <p className="vazio-texto" role="status">
            Carregando…
          </p>
        ) : (
          <>
            <header className="cabecalho">
              <div className="navegacao-mes">
                <button
                  type="button"
                  className="botao-icone"
                  aria-label="Mês anterior"
                  disabled={!r.mes_anterior}
                  onClick={() => r.mes_anterior && v.irPara(r.mes_anterior)}
                >
                  <IconeAnterior />
                </button>
                <div>
                  <small>
                    Resumo do mês · {plural(r.entradas.qtd + r.saidas.qtd, "lançamento", "lançamentos")}
                  </small>
                  <h1 className="titulo">
                    {nomeMes(r.ano_mes)} <span>{ano(r.ano_mes)}</span>
                  </h1>
                </div>
                <button
                  type="button"
                  className="botao-icone"
                  aria-label="Próximo mês"
                  disabled={!r.mes_seguinte}
                  onClick={() => r.mes_seguinte && v.irPara(r.mes_seguinte)}
                >
                  <IconeProximo />
                </button>
              </div>
            </header>

            <section className="indicadores" aria-label="Totais do mês">
              <div className="indicador saldo">
                <span>Saldo do mês</span>
                <span className="titulo num">{reais(r.saldo)}</span>
                <small>
                  {textoDiferenca(r.diferenca_mes_anterior, r.ano_mes, r.mes_anterior !== null)}
                </small>
              </div>
              <div className="indicador">
                <span>Entradas</span>
                <span className="titulo num entrada">{reais(r.entradas.total)}</span>
                <small>{plural(r.entradas.qtd, "lançamento", "lançamentos")}</small>
              </div>
              <div className="indicador">
                <span>Saídas</span>
                <span className="titulo num saida">{reais(r.saidas.total)}</span>
                <small>{plural(r.saidas.qtd, "lançamento", "lançamentos")}</small>
              </div>
            </section>

            <div className="grade-graficos">
              <section className="cartao">
                <h2 className="titulo">Saídas por categoria</h2>
                <div className="rosca-e-legenda">
                  <Rosca categorias={r.saidas_por_categoria} tamanho={184} furo={120}>
                    <small>Total</small>
                    <span className="titulo num" style={{ fontSize: 17 }}>
                      {reais(r.saidas.total)}
                    </span>
                  </Rosca>
                  <LegendaSaidas categorias={r.saidas_por_categoria} />
                </div>
              </section>

              <section className="cartao">
                <h2 className="titulo">Entradas por categoria</h2>
                <BarrasEntradas categorias={r.entradas_por_categoria} />
                <div className="nota">
                  {r.maior_gasto && (
                    <>
                      Maior gasto do mês: <strong>{r.maior_gasto.nome}</strong>.{" "}
                    </>
                  )}
                  Categorias são sugeridas automaticamente e podem ser corrigidas em cada
                  lançamento.
                </div>
              </section>
            </div>

            <section className="cartao">
              <div className="tabela-topo">
                <h2 className="titulo" style={{ margin: 0, fontSize: 18 }}>
                  Lançamentos do extrato
                </h2>
                <FiltroTipo valor={v.filtro} aoMudar={v.mudarFiltro} />
              </div>
              <TabelaLancamentos
                lancamentos={v.lancamentos}
                categorias={v.categorias}
                aoCorrigir={v.corrigir}
              />
            </section>
          </>
        )}
      </main>
    </div>
  );
}
