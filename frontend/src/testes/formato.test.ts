import {
  diaMes,
  mesAnterior,
  nomeMes,
  plural,
  reais,
  reaisComSinal,
  saldo,
  textoDiferenca,
} from "../formato";

// Intl usa espaço não separável entre "R$" e o número.
const sem = (s: string) => s.replace(/ /g, " ");

test("reais", () => {
  expect(sem(reais("1234.5"))).toBe("R$ 1.234,50");
  expect(sem(reais("0.00"))).toBe("R$ 0,00");
});

test("valores com sinal", () => {
  expect(sem(reaisComSinal("10.00", "entrada"))).toBe("+ R$ 10,00");
  expect(sem(reaisComSinal("10.00", "saida"))).toBe("− R$ 10,00");
  expect(sem(saldo("-5.5"))).toBe("−R$ 5,50");
  expect(sem(saldo("5.5"))).toBe("+R$ 5,50");
});

test("meses", () => {
  expect(nomeMes("2026-03")).toBe("Março");
  expect(mesAnterior("2026-01")).toBe("2025-12");
  expect(mesAnterior("2026-10")).toBe("2026-09");
  expect(diaMes("2026-10-05")).toBe("05/10");
});

test("texto da diferença para o mês anterior", () => {
  expect(sem(textoDiferenca("120.00", "2026-10", true))).toBe("▲ R$ 120,00 vs. setembro");
  expect(sem(textoDiferenca("-30.00", "2026-01", true))).toBe("▼ R$ 30,00 vs. dezembro");
  expect(textoDiferenca(null, "2026-10", false)).toBe("Primeiro mês registrado");
  expect(textoDiferenca(null, "2026-10", true)).toBe("Sem extrato do mês anterior");
});

test("plural", () => {
  expect(plural(1, "lançamento", "lançamentos")).toBe("1 lançamento");
  expect(plural(0, "lançamento", "lançamentos")).toBe("0 lançamentos");
});
