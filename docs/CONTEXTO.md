# Fluxo — gerenciador financeiro mensal

Contexto para implementar o app a partir do mockup. Os arquivos `Main.dc.html` (computador) e `Mobile.dc.html` (celular) que acompanham este documento são **referência visual e de comportamento** (formato do editor de design, não código de produção). Recrie a interface na stack escolhida seguindo layout, cores e interações deles.

## Objetivo
Enviar o extrato bancário do mês e ter entradas e saídas organizadas automaticamente por categoria, com um resumo gráfico. Cada mês é uma "página" própria; enviar um novo extrato cria uma página nova sem apagar as anteriores, e todos os meses ficam fáceis de consultar.

## Funcionalidades
1. **Upload de extrato**: OFX, CSV ou PDF do banco.
   - O mês é detectado pelas **datas dos lançamentos**, não pelo nome do arquivo.
   - Mês novo: cria a página do mês.
   - Mês que já existe: perguntar se quer **substituir** ou **mesclar** (mesclar sem duplicar lançamentos: usar data + valor + descrição, ou o FITID do OFX, como chave).
   - Mostrar o progresso: lançamentos lidos, período detectado, categorização.
2. **Categorização automática**:
   - Entradas: Salário, Freelance, Pix recebido, 13º salário, etc.
   - Saídas: Moradia, Alimentação, Transporte, Lazer, Assinaturas, Saúde, Outros.
   - Primeira versão: regras por palavra-chave na descrição.
   - O usuário pode corrigir a categoria de cada lançamento, e a correção vira regra para os próximos extratos.
3. **Resumo do mês**:
   - Saldo, total de entradas e total de saídas, com o número de lançamentos de cada.
   - Diferença do saldo em relação ao mês anterior.
   - Gráfico de rosca das saídas por categoria, com porcentagem e valor.
   - Barras das entradas por categoria e destaque da categoria com maior gasto.
4. **Lançamentos**: lista ou tabela com data, descrição, categoria e valor, filtrável em Todos, Entradas e Saídas.
5. **Navegação entre meses**:
   - Computador: lista lateral com o saldo de cada mês e uma mini barra das saídas por mês.
   - Celular: botões de mês que deslizam para o lado.
   - Nos dois: setas de mês anterior e próximo.
6. **Tema claro e escuro** com botão de alternância. A escolha fica salva (localStorage); na primeira visita, seguir `prefers-color-scheme`.

## Modelo de dados (sugestão)
- `Mes` (id `AAAA-MM`, arquivo de origem, data de importação)
- `Lancamento` (id, mes_id, data, descricao, valor, tipo `entrada|saida`, categoria_id, chave_dedup)
- `Categoria` (id, nome, tipo, cor)
- `RegraCategoria` (padrao, categoria_id, origem `padrao|usuario`)

Totais e porcentagens são calculados a partir dos lançamentos, nunca guardados à mão.

## Responsivo
- Abaixo de **768 px** de largura: layout de celular, que é uma tela separada e não a de computador encolhida. Acima: layout de computador.
- Alvos: 360 px (Galaxy S), 390 px (iPhone), 393 px (Poco X4 Pro), 430 px (iPhone Pro Max).
- Usar `min-height: 100dvh` (não `100vh`, que no Chrome do Android não desconta a barra de endereço).
- Usar `overflow-x: clip` na raiz (não `hidden`, que quebraria o botão fixo).
- Respeitar as áreas reservadas do aparelho com `env(safe-area-inset-*)` e a meta `viewport-fit=cover`.
- Celular: botão "Enviar extrato" fixo no rodapé (`position: sticky`) e upload em painel que sobe de baixo (bottom sheet).
- Alvos de toque com pelo menos 44 px; valores em reais com `white-space: nowrap`; descrições longas com reticências.

## Design tokens (variáveis CSS na raiz)
| Token | Escuro | Claro |
|---|---|---|
| `--bg` | #17141E | #EEEAF4 |
| `--card` | #211D2A | #FAF8FC |
| `--line` | #332D40 | #DED7E9 |
| `--ink` | #E8E4EF | #241F2D |
| `--muted` | #A9A1B8 | #5F5871 |
| `--soft` | #2A2536 | #F1EDF7 |
| `--track` | #2C2738 | #E7E1EF |
| `--side` (barra lateral / topo no celular) | #110E17 | #2A2438 |
| `--sideInk` | #ECE8F3 | #F2EEF8 |
| `--sideMuted` | #A096B0 | #BEB4D0 |
| `--sideAccent` | #BBA6E6 | #CBBAF0 |
| `--accent` | #BBA6E6 | #5C4B8C |
| `--onAccent` | #17141E | #FFFFFF |
| `--hero` (cartão do saldo) | #3B2F5C | #5C4B8C |
| `--in` (entradas) | #8FCFC2 | #2E6D65 |
| `--out` (saídas) | #EDAA82 | #A5522B |

Cores das categorias (iguais nos dois temas): Moradia #8571C8, Alimentação #4F93AD, Transporte #D7A158, Lazer #C47DA3, Assinaturas #93A85F, Saúde #5FAA8C, Outros #9A93A6.

Regras: nada de branco ou preto puros; contraste de texto de pelo menos 4,5:1; entradas e saídas diferem também em claridade e sempre levam o sinal + ou −.

## Tipografia e forma
- Títulos e números grandes: **Bricolage Grotesque** (700). Texto: **Inter** (400/500/600). Números com `font-variant-numeric: tabular-nums`.
- Cantos de 22 px nos cartões. O cartão do saldo e o logo têm o canto inferior esquerdo de 6 px (assinatura visual).
- Ícones SVG de traço, sem emoji.

## Formato de valores
`toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })`.
