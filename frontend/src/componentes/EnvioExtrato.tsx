import { useEffect, useId, useRef, useState } from "react";
import { ErroApi, api, enviarExtrato } from "../api";
import { ano, nomeMes, plural } from "../formato";
import type { Conta, Importacao, ModoImportacao } from "../tipos";
import { IconeArquivo, IconeFechar } from "./Icones";

type Etapa =
  | { tipo: "escolher" }
  | { tipo: "enviando"; arquivo: File; fracao: number }
  | { tipo: "conflito"; arquivo: File; meses: string[] }
  | { tipo: "pronto"; resultado: Importacao }
  | { tipo: "erro"; mensagem: string };

// Android não conhece o tipo de .ofx: aceitar também octet-stream e texto.
const ACEITOS = ".ofx,.qfx,.csv,.txt,text/csv,text/plain,application/x-ofx,application/octet-stream";

const NOVA_CONTA = -1;

function dataBr(iso: string): string {
  return `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
}

function nomesDosMeses(meses: string[]): string {
  const nomes = meses.map((m) => `${nomeMes(m).toLowerCase()} ${ano(m)}`);
  return nomes.length > 1 ? `${nomes.slice(0, -1).join(", ")} e ${nomes.at(-1)}` : (nomes[0] ?? "");
}

export function EnvioExtrato({
  folha,
  contas,
  aoFechar,
  aoContaCriada,
  aoConcluir,
}: {
  /** true no celular: painel que sobe de baixo. */
  folha: boolean;
  contas: Conta[];
  aoFechar: () => void;
  aoContaCriada: (c: Conta) => void;
  /** Chamado depois da importação, com o mês para abrir. */
  aoConcluir: (anoMes: string) => void;
}) {
  const [etapa, setEtapa] = useState<Etapa>({ tipo: "escolher" });
  const [contaId, setContaId] = useState<number>(contas[0]?.id ?? NOVA_CONTA);
  const [nomeConta, setNomeConta] = useState("");
  const [erroConta, setErroConta] = useState("");
  const [arrastando, setArrastando] = useState(false);
  const entradaArquivo = useRef<HTMLInputElement>(null);
  const caixa = useRef<HTMLDivElement>(null);
  const idTitulo = useId();
  const enviando = etapa.tipo === "enviando";

  useEffect(() => {
    const antes = document.activeElement as HTMLElement | null;
    caixa.current?.focus();
    return () => antes?.focus?.();
  }, []);

  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !enviando) aoFechar();
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [aoFechar, enviando]);

  async function contaParaEnvio(): Promise<number | null> {
    if (contaId !== NOVA_CONTA) return contaId;
    const nome = nomeConta.trim();
    if (!nome) {
      setErroConta("Dê um nome para a conta, como “Nubank”.");
      return null;
    }
    try {
      const conta = await api.criarConta(nome);
      aoContaCriada(conta);
      setContaId(conta.id);
      setNomeConta("");
      return conta.id;
    } catch (e) {
      setErroConta(e instanceof ErroApi ? e.message : "Não foi possível criar a conta.");
      return null;
    }
  }

  async function enviar(arquivo: File, modo: ModoImportacao | null, idConta?: number) {
    setErroConta("");
    const id = idConta ?? (await contaParaEnvio());
    if (id === null) return;
    setEtapa({ tipo: "enviando", arquivo, fracao: 0 });
    try {
      const resultado = await enviarExtrato(arquivo, id, modo, (fracao) =>
        setEtapa({ tipo: "enviando", arquivo, fracao }),
      );
      setEtapa({ tipo: "pronto", resultado });
    } catch (e) {
      if (e instanceof ErroApi && e.status === 409 && Array.isArray(e.corpo.meses_existentes)) {
        setEtapa({ tipo: "conflito", arquivo, meses: e.corpo.meses_existentes as string[] });
      } else {
        setEtapa({
          tipo: "erro",
          mensagem: e instanceof ErroApi ? e.message : "Não foi possível enviar o arquivo.",
        });
      }
    }
  }

  function escolheu(lista: FileList | null) {
    const arquivo = lista?.[0];
    if (arquivo) void enviar(arquivo, null);
  }

  return (
    <div
      className={`fundo-modal${folha ? " folha" : ""}`}
      onClick={(e) => {
        if (e.target === e.currentTarget && !enviando) aoFechar();
      }}
    >
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby={idTitulo}
        ref={caixa}
        tabIndex={-1}
      >
        {folha && <div className="alca" />}
        <div className="modal-topo">
          <h2 id={idTitulo} className="titulo">
            {folha ? "Enviar extrato" : "Enviar extrato mensal"}
          </h2>
          <button
            type="button"
            className="botao-icone limpo"
            aria-label="Fechar"
            onClick={aoFechar}
            disabled={enviando}
          >
            <IconeFechar />
          </button>
        </div>

        {etapa.tipo === "escolher" && (
          <>
            <label className="campo">
              Conta
              <select value={contaId} onChange={(e) => setContaId(Number(e.target.value))}>
                {contas.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.nome}
                  </option>
                ))}
                <option value={NOVA_CONTA}>+ Nova conta</option>
              </select>
            </label>
            {contaId === NOVA_CONTA && (
              <label className="campo">
                Nome da nova conta
                <input
                  value={nomeConta}
                  maxLength={40}
                  placeholder="Ex.: Nubank, Itaú, Cartão Inter"
                  onChange={(e) => setNomeConta(e.target.value)}
                />
              </label>
            )}
            {erroConta && (
              <p className="erro-texto" role="alert">
                {erroConta}
              </p>
            )}

            <button
              type="button"
              className={`area-arquivo${arrastando ? " arrastando" : ""}`}
              onClick={() => entradaArquivo.current?.click()}
              onDragOver={(e) => {
                e.preventDefault();
                setArrastando(true);
              }}
              onDragLeave={() => setArrastando(false)}
              onDrop={(e) => {
                e.preventDefault();
                setArrastando(false);
                escolheu(e.dataTransfer.files);
              }}
            >
              <span style={{ color: "var(--accent)" }}>
                <IconeArquivo />
              </span>
              <strong>{folha ? "Escolher arquivo" : "Arraste o arquivo ou clique para escolher"}</strong>
              <small>OFX ou CSV do banco</small>
            </button>
            <input
              ref={entradaArquivo}
              type="file"
              accept={ACEITOS}
              hidden
              onChange={(e) => {
                escolheu(e.target.files);
                e.target.value = "";
              }}
            />
            <p className="ajuda">
              O mês é detectado pelas datas do extrato. Se essa conta já tiver lançamentos no
              mesmo período, você escolhe entre substituir ou mesclar.
            </p>
          </>
        )}

        {etapa.tipo === "enviando" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }} aria-live="polite">
            <strong style={{ fontSize: 14, overflowWrap: "anywhere" }}>{etapa.arquivo.name}</strong>
            <div
              className="progresso"
              role="progressbar"
              aria-label="Envio do arquivo"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(etapa.fracao * 100)}
            >
              <div style={{ width: `${Math.max(8, etapa.fracao * 100)}%` }} />
            </div>
            <ul className="passos">
              <li>{etapa.fracao < 1 ? "… Enviando o arquivo" : "✓ Arquivo enviado"}</li>
              {etapa.fracao >= 1 && <li>… Lendo e categorizando os lançamentos</li>}
            </ul>
          </div>
        )}

        {etapa.tipo === "conflito" && (
          <>
            <div className="caixa-info">
              <strong>Essa conta já tem lançamentos em {nomesDosMeses(etapa.meses)}.</strong>
              <br />
              Mesclar acrescenta só o que ainda não está lá. Substituir apaga os lançamentos
              dessa conta nesse período e usa os do arquivo novo.
            </div>
            <div className="acoes">
              <button
                type="button"
                className="botao-principal"
                onClick={() => void enviar(etapa.arquivo, "mesclar", contaId)}
              >
                Mesclar
              </button>
              <button
                type="button"
                className="botao-secundario"
                onClick={() => void enviar(etapa.arquivo, "substituir", contaId)}
              >
                Substituir
              </button>
            </div>
          </>
        )}

        {etapa.tipo === "pronto" && <Pronto resultado={etapa.resultado} aoVer={aoConcluir} />}

        {etapa.tipo === "erro" && (
          <>
            <div className="caixa-info" role="alert">
              <strong>Não deu para importar.</strong>
              <br />
              {etapa.mensagem}
            </div>
            <button
              type="button"
              className="botao-principal"
              onClick={() => setEtapa({ tipo: "escolher" })}
            >
              Tentar outro arquivo
            </button>
          </>
        )}
      </div>
    </div>
  );
}

function Pronto({ resultado, aoVer }: { resultado: Importacao; aoVer: (m: string) => void }) {
  const meses = resultado.meses.map((m) => m.ano_mes);
  const ultimo = meses.at(-1) ?? "";
  const repetidos = resultado.qtd_lidos - resultado.qtd_inseridos - resultado.qtd_ignorados;
  return (
    <>
      <ul className="passos" aria-live="polite">
        <li>✓ {plural(resultado.qtd_lidos, "lançamento lido", "lançamentos lidos")}</li>
        <li>
          ✓ Período detectado: {dataBr(resultado.inicio)} a {dataBr(resultado.fim)}
        </li>
        <li>✓ {plural(resultado.qtd_inseridos, "lançamento novo", "lançamentos novos")}, já categorizados</li>
        {repetidos > 0 && <li>· {plural(repetidos, "já estava lá", "já estavam lá")}</li>}
        {resultado.qtd_ignorados > 0 && (
          <li>· {plural(resultado.qtd_ignorados, "com valor zero ignorado", "com valor zero ignorados")}</li>
        )}
      </ul>
      <div className="caixa-info">
        <strong>
          {meses.length > 1 ? "Páginas atualizadas: " : "Página atualizada: "}
          {meses.map((m) => nomeMes(m)).join(", ")}.
        </strong>{" "}
        Os outros meses continuam salvos.
      </div>
      <button type="button" className="botao-principal" onClick={() => aoVer(ultimo)}>
        Ver resumo de {nomeMes(ultimo)}
      </button>
    </>
  );
}
