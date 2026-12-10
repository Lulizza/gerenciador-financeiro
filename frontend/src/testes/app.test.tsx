import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "../App";
import type { Categoria, Lancamento, MesLista, ResumoMes } from "../tipos";

// --- dados de exemplo e um servidor falso em cima de fetch ---

const USUARIO = { id: 1, nome: "Ana", email: "ana@ex.com", lar: { id: 1, nome: "Casa" } };
const CATEGORIAS: Categoria[] = [
  { id: 1, nome: "Moradia", tipo: "saida", cor: "#8571C8", interna: false },
  { id: 2, nome: "Alimentação", tipo: "saida", cor: "#4F93AD", interna: false },
  { id: 7, nome: "Outros", tipo: "saida", cor: "#9A93A6", interna: false },
  { id: 8, nome: "Salário", tipo: "entrada", cor: null, interna: false },
];
const MESES: MesLista[] = [
  { ano_mes: "2026-10", saldo: "1850.00", total_entradas: "3000.00", total_saidas: "1150.00", qtd_lancamentos: 3 },
  { ano_mes: "2026-09", saldo: "2000.00", total_entradas: "3000.00", total_saidas: "1000.00", qtd_lancamentos: 2 },
];
const cat = (id: number, nome: string, cor: string | null, total: string, pct: number) => ({
  categoria_id: id, nome, cor, total, qtd: 1, porcentagem: pct,
});
const RESUMO: ResumoMes = {
  ano_mes: "2026-10",
  saldo: "1850.00",
  entradas: { total: "3000.00", qtd: 1 },
  saidas: { total: "1150.00", qtd: 2 },
  diferenca_mes_anterior: "-150.00",
  saidas_por_categoria: [cat(1, "Moradia", "#8571C8", "1000.00", 87), cat(7, "Outros", "#9A93A6", "150.00", 13)],
  entradas_por_categoria: [cat(8, "Salário", null, "3000.00", 100)],
  maior_gasto: cat(1, "Moradia", "#8571C8", "1000.00", 87),
  mes_anterior: "2026-09",
  mes_seguinte: null,
};
const LANCAMENTOS: Lancamento[] = [
  { id: 3, conta_id: 1, data: "2026-10-12", descricao: "FEIRA DO JOAO", valor: "150.00", tipo: "saida", categoria_id: 7, categoria_manual: false },
  { id: 2, conta_id: 1, data: "2026-10-07", descricao: "ALUGUEL OUTUBRO", valor: "1000.00", tipo: "saida", categoria_id: 1, categoria_manual: false },
  { id: 1, conta_id: 1, data: "2026-10-05", descricao: "PAGTO SALARIO", valor: "3000.00", tipo: "entrada", categoria_id: 8, categoria_manual: false },
];

type Rota = (corpo: unknown) => [number, unknown];
let rotas: Record<string, Rota>;
let chamadas: { metodo: string; url: string; corpo: unknown; headers: Record<string, string> }[];

function json(status: number, corpo: unknown): Response {
  return new Response(status === 204 ? null : JSON.stringify(corpo), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

beforeEach(() => {
  chamadas = [];
  localStorage.clear();
  rotas = {
    "GET /api/auth/me": () => [401, { erro: "Faça login para continuar." }],
    "POST /api/auth/login": (c) =>
      (c as { senha: string }).senha === "certa"
        ? [200, USUARIO]
        : [401, { erro: "E-mail ou senha incorretos." }],
    "POST /api/auth/logout": () => [204, null],
    "GET /api/meses": () => [200, MESES],
    "GET /api/categorias": () => [200, CATEGORIAS],
    "GET /api/contas": () => [200, [{ id: 1, nome: "Nubank" }]],
    "GET /api/meses/2026-10": () => [200, RESUMO],
    "GET /api/meses/2026-10/lancamentos": () => [200, { lancamentos: LANCAMENTOS }],
    "PATCH /api/lancamentos/3": () => [
      200,
      { lancamento: { ...LANCAMENTOS[0], categoria_id: 2, categoria_manual: true }, qtd_outros_atualizados: 2 },
    ],
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init: RequestInit = {}) => {
      const metodo = init.method ?? "GET";
      const corpo = init.body ? JSON.parse(String(init.body)) : undefined;
      chamadas.push({ metodo, url, corpo, headers: (init.headers ?? {}) as Record<string, string> });
      const rota = rotas[`${metodo} ${url}`];
      if (!rota) return json(404, { erro: "Não encontrado." });
      const [status, resposta] = rota(corpo);
      return json(status, resposta);
    }),
  );
  // Computador (largura acima de 768 px).
  vi.stubGlobal("matchMedia", (q: string) => ({
    matches: false,
    media: q,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
});

afterEach(() => vi.unstubAllGlobals());

async function entrar() {
  const u = userEvent.setup();
  render(<App />);
  await u.type(await screen.findByLabelText("E-mail"), "ana@ex.com");
  await u.type(screen.getByLabelText("Senha"), "certa");
  await u.click(screen.getByRole("button", { name: "Entrar" }));
  await screen.findByRole("heading", { name: "Outubro 2026" });
  return u;
}

test("senha errada mostra o erro do servidor", async () => {
  const u = userEvent.setup();
  render(<App />);
  await u.type(await screen.findByLabelText("E-mail"), "ana@ex.com");
  await u.type(screen.getByLabelText("Senha"), "errada");
  await u.click(screen.getByRole("button", { name: "Entrar" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("E-mail ou senha incorretos.");
});

test("login abre o mês mais recente com totais, categorias e lançamentos", async () => {
  await entrar();
  const login = chamadas.find((c) => c.url === "/api/auth/login")!;
  expect(login.headers["X-Fluxo"]).toBe("1");

  const totais = screen.getByRole("region", { name: "Totais do mês" });
  expect(within(totais).getByText(/1\.850,00/)).toBeInTheDocument();
  expect(within(totais).getByText(/▼ R\$\s150,00 vs\. setembro/)).toBeInTheDocument();
  expect(screen.getByRole("img", { name: /Moradia 87%, Outros 13%/ })).toBeInTheDocument();
  expect(screen.getByText("ALUGUEL OUTUBRO")).toBeInTheDocument();
  expect(screen.getByText(/−\sR\$\s1\.000,00/)).toBeInTheDocument();
  // Setas: não há mês seguinte.
  expect(screen.getByRole("button", { name: "Próximo mês" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Mês anterior" })).toBeEnabled();
});

test("filtro mostra só entradas", async () => {
  const u = await entrar();
  await u.click(screen.getByRole("button", { name: "Entradas" }));
  expect(screen.getByText("PAGTO SALARIO")).toBeInTheDocument();
  expect(screen.queryByText("ALUGUEL OUTUBRO")).not.toBeInTheDocument();
});

test("corrigir a categoria chama a API e avisa quantos iguais mudaram", async () => {
  const u = await entrar();
  const seletor = screen.getByLabelText("Categoria de FEIRA DO JOAO");
  // Só categorias do mesmo tipo (saída) aparecem.
  expect(within(seletor).queryByText("Salário")).not.toBeInTheDocument();
  await u.selectOptions(seletor, "2");

  const patch = chamadas.find((c) => c.metodo === "PATCH")!;
  expect(patch.corpo).toEqual({ categoria_id: 2, criar_regra: true });
  expect(await screen.findByRole("status")).toHaveTextContent(
    "Alimentação: 2 outros lançamentos iguais também mudaram",
  );
});

test("sem extratos mostra o convite para o primeiro envio", async () => {
  rotas["GET /api/meses"] = () => [200, []];
  const u = userEvent.setup();
  render(<App />);
  await u.type(await screen.findByLabelText("E-mail"), "ana@ex.com");
  await u.type(screen.getByLabelText("Senha"), "certa");
  await u.click(screen.getByRole("button", { name: "Entrar" }));
  await u.click(await screen.findByRole("button", { name: "Enviar primeiro extrato" }));
  expect(screen.getByRole("dialog", { name: "Enviar extrato mensal" })).toBeInTheDocument();
});

test("tema alterna e fica salvo", async () => {
  const u = await entrar();
  expect(document.documentElement.dataset.tema).toBe("escuro");
  await u.click(screen.getByRole("button", { name: "Mudar para tema claro" }));
  expect(document.documentElement.dataset.tema).toBe("claro");
  expect(localStorage.getItem("fluxo-theme")).toBe("light");
});

test("sessão expirada volta para o login com aviso", async () => {
  rotas["GET /api/meses"] = () => [401, { erro: "Faça login para continuar." }];
  const u = userEvent.setup();
  render(<App />);
  await u.type(await screen.findByLabelText("E-mail"), "ana@ex.com");
  await u.type(screen.getByLabelText("Senha"), "certa");
  await u.click(screen.getByRole("button", { name: "Entrar" }));
  await waitFor(() =>
    expect(screen.getByText("Sua sessão terminou. Entre de novo.")).toBeInTheDocument(),
  );
});
