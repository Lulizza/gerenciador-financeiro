// Formatação para a tela. Os valores chegam da API como texto exato ("1234.56").

const BRL = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

const MESES = [
  "Janeiro",
  "Fevereiro",
  "Março",
  "Abril",
  "Maio",
  "Junho",
  "Julho",
  "Agosto",
  "Setembro",
  "Outubro",
  "Novembro",
  "Dezembro",
];

/** "1234.5" -> "R$ 1.234,50". Só para exibir: contas de dinheiro ficam no backend. */
export function reais(valor: string | number): string {
  return BRL.format(Number(valor));
}

/** Valor com sinal: "+ R$ 10,00" ou "− R$ 10,00" (sinal de menos de verdade, U+2212). */
export function reaisComSinal(valor: string, tipo: "entrada" | "saida"): string {
  return (tipo === "entrada" ? "+ " : "− ") + reais(valor);
}

/** Saldo: "+R$ 10,00" ou "−R$ 10,00". */
export function saldo(valor: string): string {
  const n = Number(valor);
  return (n < 0 ? "−" : "+") + reais(Math.abs(n));
}

export function nomeMes(anoMes: string): string {
  const mes = Number(anoMes.slice(5, 7));
  return MESES[mes - 1] ?? anoMes;
}

export function nomeMesCurto(anoMes: string): string {
  return nomeMes(anoMes).slice(0, 3);
}

export function ano(anoMes: string): string {
  return anoMes.slice(0, 4);
}

/** "2026-10" -> "2026-09" */
export function mesAnterior(anoMes: string): string {
  const a = Number(anoMes.slice(0, 4));
  const m = Number(anoMes.slice(5, 7));
  return m === 1 ? `${a - 1}-12` : `${a}-${String(m - 1).padStart(2, "0")}`;
}

/** "2026-10-05" -> "05/10" */
export function diaMes(data: string): string {
  return `${data.slice(8, 10)}/${data.slice(5, 7)}`;
}

/** Texto abaixo do saldo: "▲ R$ 120,00 vs. setembro". */
export function textoDiferenca(
  diferenca: string | null,
  anoMes: string,
  temMesAnterior: boolean,
): string {
  if (diferenca === null) {
    return temMesAnterior ? "Sem extrato do mês anterior" : "Primeiro mês registrado";
  }
  const n = Number(diferenca);
  const seta = n >= 0 ? "▲" : "▼";
  return `${seta} ${reais(Math.abs(n))} vs. ${nomeMes(mesAnterior(anoMes)).toLowerCase()}`;
}

export function plural(n: number, um: string, varios: string): string {
  return `${n} ${n === 1 ? um : varios}`;
}
