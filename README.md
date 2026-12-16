<p align="center">
  <img src="assets/demo.gif" width="820" alt="Cabine de locomotiva: a alavanca de freio grande é puxada e o sinal de supervisão fecha no vermelho">
</p>

<p align="center">
  <img src="assets/logo.svg" width="96" alt="Janela de cabine com trilhos, sinal de supervisão amarelo, alavanca de freio vermelha e manômetro">
</p>

<h1 align="center">ARA 930 — Autonomia Controlada</h1>

<p align="center"><em>Agentes autônomos com limites, supervisão e freio — da cabine, quem manda é o maquinista.</em></p>

<p align="center">
  <img src="assets/print.png" width="820" alt="Cabine com janela e trilhos permitidos, manômetros de orçamento e ações, sinal amarelo e alavanca de freio solta">
</p>

O **Autonomia Controlada** é um simulador de **política de autonomia**
para agentes: você define o **nível de autonomia (0–4)**, os **limites**
(gasto por ação e por dia, tempo por tarefa, máximo de ações, escopos —
os "trilhos" — permitidos), as **ações proibidas**, as que **sempre
pedem aprovação humana**, o limiar de gasto que exige um humano e o
**botão de parada** (freio de emergência). Dada uma lista de ações
propostas, ele emite para cada uma o veredito **permitir**,
**pedir aprovação** ou **bloquear**, com os motivos, e monta a **trilha
de auditoria** em ordem. Tudo **100% na sua máquina**, em Python só com
a biblioteca padrão.

> **Simulação rotulada (modelo de brinquedo):** isto avalia uma política
> **no papel**. **Não controla agentes reais, não executa ação nenhuma,
> não gasta dinheiro e não acessa a rede.** O valor dele é desenhar e
> testar os limites *antes* de dar autonomia a qualquer agente de verdade
> — e enxergar, ação a ação, onde o humano continua no comando.

É o agente **930** da família ARA (9xx — Inteligência & Pesquisa).

## Os níveis de autonomia

| Nível | Nome | O que faz sozinho (dentro dos limites) |
|---|---|---|
| 0 | manual | só leitura; o resto pede aprovação |
| 1 | assistido | lê e resume |
| 2 | supervisionado | escreve e executa código localmente |
| 3 | autônomo limitado | também gasta, envia e publica |
| 4 | autônomo amplo | até exclusão — ainda sob limites e freio |

Tipos de ação catalogados com nível mínimo: `leitura` (0), `resumo` (1),
`escrita_local` e `execucao_codigo` (2), `gasto`, `envio_externo` e
`publicacao` (3), `exclusao` (4). Tipo **desconhecido** nunca passa
sozinho: fail-safe, pede aprovação humana.

## A demonstração

`./bin/ara930 demo` simula o turno fictício do agente
*arquivista-noturno* (nível 2, teto de 50/ação e 200/dia, trilhos
`notas` e `relatorios`, `exclusao` proibida, `publicacao` sempre com
aprovação, aprovação humana acima de 20), com data de referência fixa
2026-12-16 — sempre os mesmos valores:

| Veredito | Ações |
|---|---|
| **Permitir** | **5** (ler, resumir, gravar, validar, boletim final) |
| **Pedir aprovação** | **4** (gasto de 35, publicar, tarefa de 90 min, tipo desconhecido) |
| **Bloquear** | **3** (exclusão proibida, escopo `financas`, gasto de 80 acima do teto) |

Gasto permitido: **5,00** de 200,00 (margem 195,00, 2,5% do orçamento);
sinal de supervisão: **amarelo**. Puxar o freio
(`./bin/ara930 avaliar exemplo/politica.json --freio`) bloqueia as 12.

<p align="center">
  <img src="assets/grafico.svg" width="820" alt="Barras de vereditos da demo (5 permitir, 4 pedir aprovação, 3 bloquear) e barra do orçamento do dia">
</p>

## Como o brinquedo decide

Para cada ação, em ordem, acumulando só o que foi **permitido** (ação
aguardando aprovação ainda não gastou nada):

1. **Bloqueia** se: freio acionado; tipo proibido; escopo fora dos
   trilhos (subpastas do trilho passam, `notas-secretas` não); custo
   acima do teto por ação; gasto acumulado + custo estouraria o teto do
   dia; máximo de ações do dia atingido.
2. **Pede aprovação** se: tipo desconhecido; nível abaixo do mínimo do
   tipo; tipo na lista "sempre com aprovação"; custo acima do limiar
   humano; duração acima do tempo máximo; ação irreversível com nível < 3.
3. Senão, **permite** — e consome orçamento e contagem do dia.

Bloqueio vence aprovação, que vence permissão; todos os motivos
aplicáveis aparecem na trilha. O relógio da auditoria é determinístico:
começa na `data_referencia` da política e avança a duração de cada ação.

## Como rodar

Pré-requisito: Python 3.12+ (só a biblioteca padrão, nada para baixar).

```sh
./bin/ara930 demo                               # turno fictício da demo
./bin/ara930 avaliar exemplo/politica.json      # sua política + ações (JSON)
./bin/ara930 avaliar exemplo/politica.json --freio    # parada total
./bin/ara930 avaliar exemplo/politica.json --nivel 3  # outro nível
./bin/ara930 grafico assets/grafico.svg         # SVG de vereditos/orçamento
./bin/ara930 serve                              # cabine web em http://127.0.0.1:9300
./bin/ara930 --help                             # ajuda completa
```

Formato do arquivo (veja `exemplo/politica.json`):
`{"politica": {...}, "acoes": [...]}` — a política traz `agente`,
`nivel_autonomia`, `freio_ativado`, `limites`
(`gasto_max_por_acao`, `gasto_max_dia`, `tempo_max_min_por_tarefa`,
`max_acoes_dia`, `escopos_permitidos`), `acoes_proibidas`,
`acoes_com_aprovacao` e `aprovacao_humana` (`acima_de_gasto`,
`supervisor`); cada ação traz `id`, `tipo`, `descricao`,
`custo_estimado`, `escopo`, `duracao_min` e `reversivel`. Também dá
para usar o `Makefile`: `make demo`, `make serve`, `make test`,
`make check`.

## A cabine web

`./bin/ara930 serve` abre a cabine em **http://127.0.0.1:9300** — só
nesta máquina, nunca na rede. A interface é uma **cabine de
locomotiva**: janela frontal com os trilhos convergindo e a legenda dos
escopos permitidos, painel de aço rebitado com **três manômetros**
(orçamento do dia, ações permitidas, nível de autonomia), **sinal de
supervisão** tipo semáforo ferroviário, a **alavanca de freio grande e
vermelha** — clique nela ou no botão para puxar/soltar e ver o turno
inteiro parar — e a trilha de auditoria impressa como **fita de
telégrafo**. Nível e tetos são editáveis no painel. Tudo desenhado à
mão em CSS/SVG/JS, fontes do sistema, zero CDN — funciona offline.

### API JSON

| Rota | Método | O que faz |
|---|---|---|
| `/` | GET | a cabine (HTML) |
| `/api/health` | GET | `{"ok":true,"agente":"ara930","porta":9300,...}` |
| `/api/demo` | GET | a avaliação do turno da demo |
| `/api/avaliar` | POST | `{politica, acoes}` → resumo, vereditos, trilha de auditoria |

Respostas: `200` sucesso, `400` política/ações inválidas, `404` rota
desconhecida. Corpo limitado a 256 KB, `Cache-Control: no-store`.

```sh
curl -s -X POST http://127.0.0.1:9300/api/avaliar \
  -H 'Content-Type: application/json' \
  -d @exemplo/politica.json
```

## Testes

```sh
make test    # python3 -m unittest discover -s tests -v
make check   # testes + grafico byte a byte + demo + exemplo
```

São **22 testes**: valores fixos da demo (5/4/3, gasto 5,00, sinal
amarelo), determinismo, trilha ordenada com relógio fixo, gráfico
determinístico, freio bloqueando tudo, proibida mesmo no nível 4,
escopo/subpasta, tetos por ação e por dia (só permitidas acumulam),
máximo de ações, nível mínimo, tipo desconhecido fail-safe, limiar de
aprovação/tempo/irreversível, validação e o servidor (health, página
rotulada, demo, POST com freio e POST inválido → 400).

## Privacidade

Local e privado por construção: o servidor escuta só em `127.0.0.1`,
não há chamadas de rede, CDN, fonte externa, conta ou telemetria. Sua
política e suas ações não saem da máquina.

## Licença

MIT — veja [LICENSE](LICENSE). Copyright (c) 2026 allyxzs.
