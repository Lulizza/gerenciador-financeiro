// Cliente da API. A sessão é um cookie httpOnly; o JavaScript nunca vê o token.
// Requisições que alteram dados levam X-Fluxo: 1 (proteção CSRF do backend).

import type {
  Categoria,
  Conta,
  Importacao,
  Lancamento,
  MesLista,
  ModoImportacao,
  ResumoMes,
  Tipo,
  Usuario,
} from "./tipos";

// Vazio: mesma origem (o Vite faz proxy de /api em dev). No app Android, a URL do servidor.
const BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

export class ErroApi extends Error {
  constructor(
    readonly status: number,
    mensagem: string,
    readonly corpo: Record<string, unknown> = {},
  ) {
    super(mensagem);
  }
}

async function erroDe(resp: Response): Promise<ErroApi> {
  let corpo: Record<string, unknown> = {};
  try {
    corpo = await resp.json();
  } catch {
    // resposta sem JSON (proxy, servidor fora do ar)
  }
  const msg =
    typeof corpo.erro === "string" ? corpo.erro : "Não foi possível falar com o servidor.";
  return new ErroApi(resp.status, msg, corpo);
}

async function pedir<T>(metodo: string, caminho: string, corpo?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  if (metodo !== "GET") headers["X-Fluxo"] = "1";
  if (corpo !== undefined) headers["Content-Type"] = "application/json";
  let resp: Response;
  try {
    resp = await fetch(BASE + caminho, {
      method: metodo,
      credentials: "include",
      headers,
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
    });
  } catch {
    throw new ErroApi(0, "Sem conexão com o servidor. Verifique a internet.");
  }
  if (!resp.ok) throw await erroDe(resp);
  if (resp.status === 204) return undefined as T;
  return resp.json() as Promise<T>;
}

export const api = {
  eu: () => pedir<Usuario>("GET", "/api/auth/me"),
  entrar: (email: string, senha: string) =>
    pedir<Usuario>("POST", "/api/auth/login", { email, senha }),
  sair: () => pedir<void>("POST", "/api/auth/logout"),

  contas: () => pedir<Conta[]>("GET", "/api/contas"),
  criarConta: (nome: string) => pedir<Conta>("POST", "/api/contas", { nome }),
  categorias: () => pedir<Categoria[]>("GET", "/api/categorias"),

  meses: () => pedir<MesLista[]>("GET", "/api/meses"),
  resumo: (anoMes: string) => pedir<ResumoMes>("GET", `/api/meses/${anoMes}`),
  lancamentos: (anoMes: string, tipo?: Tipo) =>
    pedir<{ lancamentos: Lancamento[] }>(
      "GET",
      `/api/meses/${anoMes}/lancamentos${tipo ? `?tipo=${tipo}` : ""}`,
    ).then((r) => r.lancamentos),

  corrigirCategoria: (id: number, categoriaId: number, criarRegra: boolean) =>
    pedir<{ lancamento: Lancamento; qtd_outros_atualizados: number }>(
      "PATCH",
      `/api/lancamentos/${id}`,
      { categoria_id: categoriaId, criar_regra: criarRegra },
    ),
};

/**
 * Envio de extrato com progresso do upload. Usa XMLHttpRequest porque fetch não
 * informa o progresso do envio. Rejeita com ErroApi; 409 traz `meses_existentes`.
 */
export function enviarExtrato(
  arquivo: File,
  contaId: number,
  modo: ModoImportacao | null,
  aoProgredir: (fracao: number) => void,
): Promise<Importacao> {
  const dados = new FormData();
  dados.append("arquivo", arquivo);
  dados.append("conta_id", String(contaId));
  if (modo) dados.append("modo", modo);

  return new Promise((resolver, rejeitar) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", BASE + "/api/importacoes");
    xhr.withCredentials = true;
    xhr.setRequestHeader("X-Fluxo", "1");
    xhr.responseType = "json";
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) aoProgredir(e.loaded / e.total);
    };
    xhr.onload = () => {
      const corpo = (xhr.response ?? {}) as Record<string, unknown>;
      if (xhr.status >= 200 && xhr.status < 300) {
        resolver(corpo as unknown as Importacao);
      } else {
        const msg =
          typeof corpo.erro === "string" ? corpo.erro : "Não foi possível enviar o arquivo.";
        rejeitar(new ErroApi(xhr.status, msg, corpo));
      }
    };
    xhr.onerror = () =>
      rejeitar(new ErroApi(0, "Sem conexão com o servidor. Verifique a internet."));
    xhr.send(dados);
  });
}
