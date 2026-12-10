// Formatos das respostas da API. Dinheiro vem como texto ("1234.56").

export type Tipo = "entrada" | "saida";

export interface Usuario {
  id: number;
  nome: string;
  email: string;
  lar: { id: number; nome: string };
}

export interface Conta {
  id: number;
  nome: string;
}

export interface Categoria {
  id: number;
  nome: string;
  tipo: Tipo;
  cor: string | null;
  interna: boolean;
}

export interface MesLista {
  ano_mes: string;
  saldo: string;
  total_entradas: string;
  total_saidas: string;
  qtd_lancamentos: number;
}

export interface CategoriaResumo {
  categoria_id: number;
  nome: string;
  cor: string | null;
  total: string;
  qtd: number;
  porcentagem: number;
}

export interface ResumoMes {
  ano_mes: string;
  saldo: string;
  entradas: { total: string; qtd: number };
  saidas: { total: string; qtd: number };
  diferenca_mes_anterior: string | null;
  saidas_por_categoria: CategoriaResumo[];
  entradas_por_categoria: CategoriaResumo[];
  maior_gasto: CategoriaResumo | null;
  mes_anterior: string | null;
  mes_seguinte: string | null;
}

export interface Lancamento {
  id: number;
  conta_id: number;
  data: string;
  descricao: string;
  valor: string;
  tipo: Tipo;
  categoria_id: number;
  categoria_manual: boolean;
}

export interface Importacao {
  id: number;
  conta_id: number;
  formato: "ofx" | "csv" | "pdf";
  qtd_lidos: number;
  qtd_inseridos: number;
  qtd_ignorados: number;
  inicio: string;
  fim: string;
  meses: { ano_mes: string; qtd_lidos: number; qtd_inseridos: number }[];
}

export type ModoImportacao = "substituir" | "mesclar";
