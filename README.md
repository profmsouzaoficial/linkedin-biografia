# Biografia Profissional — série para o LinkedIn

Uma publicação por semana, em ordem cronológica, contando a trajetória profissional a
partir do Currículo Lattes. Cada capítulo é um texto curto em primeira pessoa mais um
cartão 1200×1200 — e **nada é publicado sem a sua aprovação pelo WhatsApp**.

- Perfil de destino: <https://www.linkedin.com/in/profmsouzaoficial/>
- Workflow no n8n: `Personal Linked In` (`Bq0YFNtW2ELn8xnO`)
- 29 capítulos, de 2000 a 2026 — cerca de 7 meses de série

---

## Como está montado

```
conteudo/posts.json      ← a série inteira: texto, período, título, chips, legenda
imagens/*.jpg            ← os 29 cartões (o .png é só prévia)
scripts/gerar_imagens.py ← gera os cartões a partir do posts.json
n8n/build_workflow.py    ← reconstrói e envia o workflow pela API do n8n
n8n/workflow.json        ← o workflow como está hoje (19 nós)
docs/                    ← guia do app LinkedIn, pendências, manual de operação
```

## Os capítulos

| # | Período | Capítulo |
|---:|---|---|
| 1 | 2000 — 2004 | Biologia em Seropédica: o dia em que medi um ácaro |
| 2 | 2004 — 2007 | Da biologia à engenharia biomédica: modelar um hospital |
| 3 | 2006 — 2008 | Primeira sala de aula: bioestatística para enfermagem |
| 4 | 2007 — 2010 | O professor itinerante |
| 5 | 2008 — 2012 | Amostragem complexa: quando a média mente |
| 6 | 2009 — 2011 | Estatística para quem tem medo de estatística |
| 7 | 2010 | O plano amostral que mediu a alfabetização de Minas |
| 8 | 2012 — 2015 | Estatística para quem vai decidir |
| 9 | 2013 — 2015 | O concurso que mudou meu endereço |
| 10 | 2014 — 2015 | Pesquisa operacional para quem decide |
| 11 | 2014 — atual | A doença que o Brasil esqueceu |
| 12 | 2013 — 2021 | Quem adoece depois do contato |
| 13 | 2016 — 2017 | Dois programas de computador e um hábito |
| 14 | 2017 | Um aplicativo para orientar quem trata hanseníase |
| 15 | 2017 — 2021 | Uma tese para prever a doença |
| 16 | 2017 — atual | Ilha Brava: ciência onde a água mudou |
| 17 | 2019 — 2020 | San Diego, laboratório de bioinformática |
| 18 | 2021 | O dia em que o algoritmo virou tese |
| 19 | 2022 | IA embarcada numa startup do Vale |
| 20 | 2022 — 2023 | Uma caneta que sente o frio e o calor |
| 21 | 2022 — 2026 | Ensinar professores a ensinar com IA |
| 22 | 2022 | Uma tese de doutorado em música |
| 23 | 2023 — 2026 | Da sala de aula para o produto |
| 24 | 2024 — 2025 | 817 mil registros e a pergunta que ninguém faz |
| 25 | 2024 | Voltar para casa por outra porta |
| 26 | 2024 — atual | O mosquito, o rejeito e o celular do vizinho |
| 27 | 2025 | Do ESP32 ao sinal da escola |
| 28 | 2025 — 2026 | Tecnologia e inovação em saúde |
| 29 | 2026 | O próximo capítulo |

## Regra editorial

Todo fato dos capítulos tem lastro no Lattes — cada post no `posts.json` carrega o campo
`fonte_lattes` com as linhas do PDF. A reflexão de fechamento de cada texto é editorial
(sua voz, mas escrita por mim): é o que você revisa antes de aprovar.

Nada de número inventado, prêmio inexistente ou data aproximada disfarçada de exata.
Onde o Lattes não registra (por exemplo, o reconhecimento como docente permanente do
PROFBIO), o texto evita a afirmação específica.

## Comandos

```bash
python3 scripts/gerar_imagens.py          # regera os 29 cartões
python3 scripts/gerar_imagens.py 7 13     # regera só os capítulos 7 e 13
python3 n8n/build_workflow.py --dry-run   # mostra o workflow sem enviar
python3 n8n/build_workflow.py             # envia para o n8n
```

## Por onde começar

1. `docs/01-guia-app-linkedin.md` — criar o app do LinkedIn e conectar a credencial
2. `docs/03-como-o-workflow-funciona.md` — manual de operação

Para atualizar as imagens ou o texto no repositório público depois de editar aqui:

```bash
./scripts/publicar_repo.sh
```
