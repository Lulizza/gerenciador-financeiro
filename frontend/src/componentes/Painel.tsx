import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ErroApi, api } from "../api";
import { plural } from "../formato";
import { useCelular, useTema } from "../tema";
import type { Categoria, Conta, Lancamento, MesLista, ResumoMes, Usuario } from "../tipos";
import { EnvioExtrato } from "./EnvioExtrato";
import type { Filtro } from "./Lancamentos";
import { LayoutCelular } from "./LayoutCelular";
import { LayoutComputador } from "./LayoutComputador";

/** Tudo o que os dois layouts mostram e fazem. */
export interface Vista {
  usuario: Usuario;
  meses: MesLista[];
  anoMes: string | null;
  resumo: ResumoMes | null;
  lancamentos: Lancamento[];
  filtro: Filtro;
  categorias: Map<number, Categoria>;
  escuro: boolean;
  irPara: (anoMes: string) => void;
  mudarFiltro: (f: Filtro) => void;
  abrirEnvio: () => void;
  corrigir: (l: Lancamento, categoriaId: number) => void;
  alternarTema: () => void;
  sair: () => void;
}

export function Painel({
  usuario,
  aoSair,
  aoSessaoExpirar,
}: {
  usuario: Usuario;
  aoSair: () => void;
  aoSessaoExpirar: () => void;
}) {
  const celular = useCelular();
  const [tema, alternarTema] = useTema();
  const [meses, setMeses] = useState<MesLista[] | null>(null);
  const [categorias, setCategorias] = useState<Map<number, Categoria>>(new Map());
  const [contas, setContas] = useState<Conta[]>([]);
  const [anoMes, setAnoMes] = useState<string | null>(null);
  const [resumo, setResumo] = useState<ResumoMes | null>(null);
  const [lancamentos, setLancamentos] = useState<Lancamento[]>([]);
  const [filtro, setFiltro] = useState<Filtro>("todos");
  const [envioAberto, setEnvioAberto] = useState(false);
  const [aviso, setAviso] = useState("");
  const [erro, setErro] = useState("");
  const pedidoAtual = useRef(0);

  const tratarErro = useCallback(
    (e: unknown) => {
      if (e instanceof ErroApi && e.status === 401) aoSessaoExpirar();
      else setAviso(e instanceof ErroApi ? e.message : "Algo deu errado. Tente de novo.");
    },
    [aoSessaoExpirar],
  );

  const carregarMeses = useCallback(async () => {
    const lista = await api.meses();
    setMeses(lista);
    return lista;
  }, []);

  useEffect(() => {
    Promise.all([carregarMeses(), api.categorias(), api.contas()])
      .then(([lista, cats, cts]) => {
        setCategorias(new Map(cats.map((c) => [c.id, c])));
        setContas(cts);
        setAnoMes(lista[0]?.ano_mes ?? null);
      })
      .catch((e) => {
        if (e instanceof ErroApi && e.status === 401) aoSessaoExpirar();
        else setErro(e instanceof ErroApi ? e.message : "Não foi possível carregar.");
      });
  }, [carregarMeses, aoSessaoExpirar]);

  const carregarMes = useCallback(
    async (mes: string) => {
      const pedido = ++pedidoAtual.current;
      try {
        const [r, ls] = await Promise.all([api.resumo(mes), api.lancamentos(mes)]);
        if (pedido !== pedidoAtual.current) return; // a pessoa já trocou de mês
        setResumo(r);
        setLancamentos(ls);
      } catch (e) {
        if (pedido === pedidoAtual.current) tratarErro(e);
      }
    },
    [tratarErro],
  );

  useEffect(() => {
    if (anoMes) void carregarMes(anoMes);
  }, [anoMes, carregarMes]);

  useEffect(() => {
    if (!aviso) return;
    const t = setTimeout(() => setAviso(""), 4500);
    return () => clearTimeout(t);
  }, [aviso]);

  const irPara = useCallback((mes: string) => {
    setAnoMes(mes);
    setFiltro("todos");
  }, []);

  const corrigir = useCallback(
    async (l: Lancamento, categoriaId: number) => {
      if (l.categoria_id === categoriaId || !anoMes) return;
      setLancamentos((ls) =>
        ls.map((x) => (x.id === l.id ? { ...x, categoria_id: categoriaId, categoria_manual: true } : x)),
      );
      try {
        const r = await api.corrigirCategoria(l.id, categoriaId, true);
        const nome = categorias.get(categoriaId)?.nome ?? "";
        setAviso(
          r.qtd_outros_atualizados > 0
            ? `${nome}: ${plural(r.qtd_outros_atualizados, "outro lançamento igual também mudou", "outros lançamentos iguais também mudaram")}. Os próximos extratos seguem essa escolha.`
            : `Categoria alterada para ${nome}. Os próximos extratos seguem essa escolha.`,
        );
      } catch (e) {
        tratarErro(e);
      }
      await carregarMes(anoMes);
    },
    [anoMes, carregarMes, categorias, tratarErro],
  );

  const sair = useCallback(async () => {
    try {
      await api.sair();
    } finally {
      aoSair();
    }
  }, [aoSair]);

  const concluirEnvio = useCallback(
    async (mes: string) => {
      setEnvioAberto(false);
      try {
        await carregarMeses();
      } catch (e) {
        tratarErro(e);
      }
      if (mes === anoMes) void carregarMes(mes);
      else irPara(mes);
    },
    [anoMes, carregarMes, carregarMeses, irPara, tratarErro],
  );

  const filtrados = useMemo(
    () => (filtro === "todos" ? lancamentos : lancamentos.filter((l) => l.tipo === filtro)),
    [lancamentos, filtro],
  );

  if (erro) {
    return (
      <div className="carregando" role="alert">
        {erro}
      </div>
    );
  }
  if (meses === null) return <div className="carregando">Carregando…</div>;

  const vista: Vista = {
    usuario,
    meses,
    anoMes,
    resumo: resumo && resumo.ano_mes === anoMes ? resumo : null,
    lancamentos: filtrados,
    filtro,
    categorias,
    escuro: tema === "escuro",
    irPara,
    mudarFiltro: setFiltro,
    abrirEnvio: () => setEnvioAberto(true),
    corrigir: (l, c) => void corrigir(l, c),
    alternarTema,
    sair: () => void sair(),
  };

  return (
    <>
      {celular ? <LayoutCelular {...vista} /> : <LayoutComputador {...vista} />}
      {envioAberto && (
        <EnvioExtrato
          folha={celular}
          contas={contas}
          aoFechar={() => setEnvioAberto(false)}
          aoContaCriada={(c) => setContas((cs) => [...cs, c].sort((a, b) => a.nome.localeCompare(b.nome)))}
          aoConcluir={(m) => void concluirEnvio(m)}
        />
      )}
      {aviso && (
        <div className={`aviso${celular ? " acima-da-barra" : ""}`} role="status">
          {aviso}
        </div>
      )}
    </>
  );
}
