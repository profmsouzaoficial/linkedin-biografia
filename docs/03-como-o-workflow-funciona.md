# Como o workflow funciona

Workflow: **Personal Linked In** (`Bq0YFNtW2ELn8xnO`)
<https://n8n.sparklingtech.com.br/workflow/Bq0YFNtW2ELn8xnO>

---

## O desenho em uma imagem

```
Schedule Trigger (segunda, 08:00)
        │
        ▼
   Config ──────────────► constantes: repo, whatsapp, versão da API
        │
        ▼
   Buscar posts ─────────► conteudo/posts.json do GitHub (fonte única da verdade)
        │
        ▼
   Planejar capítulo ────► lê o estado, escolhe o próximo n, monta a legenda
        │
        ▼
   Montar mensagem ──────► texto do WhatsApp com os dois links
        │
        ▼
   Enviar aprovação ─────► WhatsApp (Evolution)
        │
        ▼
   Aguardar aprovação ───► Wait (webhook) — fica parado até você clicar
        │
        ▼
   Aprovado? ──── não ──► Registrar nada ──► Avisar nada ("não publicado")
        │ sim
        ▼
   Checar duplicidade ──► Pode publicar? ── não ──► Registrar nada
        │ sim
        ▼
   Meu perfil LinkedIn ──► GET /v2/userinfo        (descobre seu URN)
        │
        ▼
   Iniciar upload ───────► POST /rest/images       (abre o upload da imagem)
        │
        ▼
   Buscar imagem ────────► GET raw.githubusercontent (baixa o cartão 1200×1200)
        │
        ▼
   Enviar bytes ─────────► PUT url pré-assinada    (sobe a imagem, sem auth)
        │
        ▼
   Publicar post ────────► POST /rest/posts        (texto + imagem + altText)
        │
        ▼
   Registrar publicação ─► avança o ponteiro da série
        │
        ▼
   Avisar publicado ─────► WhatsApp ("no ar, próximo é o capítulo N")
```

## O estado da série

Duas variáveis no `staticData` do workflow:

| Variável | Significado |
|---|---|
| `proximo` | capítulo que será proposto na próxima segunda |
| `publicado` | último capítulo efetivamente publicado |

Regras:

- **Nunca pula, nunca repete.** O ponteiro só avança depois do `POST /rest/posts`
  responder 201. Se a publicação falhar, a próxima segunda repropõe o mesmo capítulo.
- **Aprovação perdida não atrasa a série de forma errada.** Se você não clicar, o
  capítulo continua sendo o próximo. Na semana seguinte ele te chama de novo com o
  mesmo capítulo — e a mensagem diz isso.
- **Clique duplo não duplica post.** Antes de publicar, o nó `Checar duplicidade`
  compara `n > publicado`. Se outra execução já publicou aquele capítulo, esta apenas
  avisa e encerra.

## Aprovar pelo WhatsApp

A mensagem chega com o texto completo do capítulo e dois links:

- **✅ Aprovar e publicar** → publica em ~5 segundos e te manda a confirmação;
- **⏸️ Segurar este capítulo** → não publica, não avança; na segunda seguinte ele volta.

Os links são assinados e apontam para a execução específica que está esperando. Não
existem duas execuções ativas para o mesmo capítulo em circunstâncias normais.

## Operação do dia a dia

### Trocar o horário

Nó `Schedule Trigger` → dia da semana e hora. O fuso é o da instância do n8n
(confira em Settings; o padrão é o do servidor).

### Editar o texto de um capítulo

1. Abra `conteudo/posts.json` no repositório do GitHub.
2. Edite o campo `legenda` do capítulo.
3. Commit. Pronto — o workflow lê esse arquivo toda segunda.

O cartão de imagem **não** se regenera sozinho: se mudar o `titulo`, `periodo`,
`instituicao`, `local`, `sinopse` ou `chips`, rode de novo:

```bash
python3 scripts/gerar_imagens.py 12      # só o capítulo 12
python3 scripts/gerar_imagens.py         # todos os 29
```

### Pular ou repetir um capítulo

No nó `Config`, preencha `forcarCapitulo` com o número desejado (ex.: `7`).
Vale **uma vez só** — depois a série retoma de onde parou. Deixe vazio para desligar.

### Pausar a série

Desative o workflow (chave no topo). Nada é publicado e nada é enviado.

### Recomeçar do zero

O estado vive no `staticData`. Para zerar, abra o nó `Planejar capítulo` e acrescente
uma linha no início do código:

```js
state.proximo = 1; state.publicado = 0;
```

Execute o workflow uma vez (`Execute workflow`) e remova a linha depois.

## Limites e falhas conhecidas

| Situação | O que acontece | O que fazer |
|---|---|---|
| Token do LinkedIn venceu (60 dias) | `401` no nó `Meu perfil LinkedIn` | reconectar a credencial |
| GitHub fora do ar | `Buscar posts` falha antes de qualquer envio | nada publicado, nada perdido |
| LinkedIn muda a versão da API | `426 NONEXISTENT_VERSION` | atualizar `linkedinVersion` no nó `Config` |
| Imagem > 36 megapixels | `400` no upload | nossos cartões têm 1,4 MP |
| Texto > 3.000 caracteres | `400 FIELD_LENGTH_TOO_LONG` | o maior capítulo tem 1.169 |
| Você ignora a aprovação por semanas | nada publica; a série espera | a mensagem semanal insiste |
| Link do WhatsApp vem com `localhost` | `N8N_EDITOR_BASE_URL` não está configurado | definir a URL pública e reiniciar o container |

## Sobre a segurança do link de aprovação

O link aponta para `https://n8n.sparklingtech.com.br/webhook-waiting/{id-da-execução}?decisao=aprovar`.
Nesta versão do n8n esse endereço **não é assinado** (a assinatura só é exigida na
operação *Send and Wait*, que não usamos). Duas consequências práticas:

- o `?decisao=` funciona sem token — é assim que o botão distingue aprovar de segurar;
- quem adivinhar o endereço durante a janela de espera consegue disparar a publicação
  **do capítulo que já estava programado**. Não dá acesso a nada além disso: não lê
  credenciais, não publica outro texto, não altera o ponteiro da série para outro
  capítulo.

Se isso te incomodar, o caminho é migrar o nó `Aguardar aprovação` para a operação
*Send and Wait* (que assina o link) — mas ela exige e-mail configurado no n8n.

## Gatilho manual (para testar ou refazer um capítulo)

Além da agenda de segunda 08:00, o workflow tem um segundo gatilho:

```
https://n8n.sparklingtech.com.br/webhook/serie-biografica-testar
```

Abrir essa URL no navegador dispara a série **agora**, com o mesmo fluxo e a mesma
aprovação por WhatsApp. Serve para testar sem esperar segunda, ou para recuperar um
capítulo que ficou para trás. Cuidado: cada disparo manda uma mensagem no WhatsApp e
cria uma execução em espera.

Para publicar um capítulo específico, mude o `forcarCapitulo` no nó `Config` para o
número desejado antes de disparar.

## Dois defeitos encontrados no primeiro teste (30/11/2026)

Registrados porque o mesmo tipo de erro pode voltar:

| Sintoma | Causa | Correção |
|---|---|---|
| Workflow não ativava: `Unrecognized node type: n8n-nodes-base.evolutionApi` | o tipo do nó comunitário estava errado | o tipo correto é `n8n-nodes-evolution-api.evolutionApi` |
| Link do WhatsApp levava a 404 | faltava o `?` antes de `decisao` (o `resumeUrl` não tem query string) | `...?decisao=aprovar` |
| Aprovação chegava com o texto cortado em 700 caracteres | preview truncado no nó `Planejar capitulo` | passou a enviar a legenda integral |

Um terceiro, do teste e não do workflow: `DELETE /rest/posts/{urn}` exige o URN
**URL-encoded** no caminho, senão o LinkedIn responde `Syntax exception in path variables`.

## Custo de API

Cada publicação gasta **5 requisições**: `userinfo`, `initializeUpload`, `upload` e
`posts` (mais uma leitura do GitHub). O limite do LinkedIn é de **150 por dia por
membro**. Publicar uma vez por semana usa 0,5% disso.

## Por que HTTP Request e não o nó nativo

Ver `docs/01-guia-app-linkedin.md`, seção final. Resumo: o n8n 2.7.5 envia
`LinkedIn-Version: 202504`, aposentado em 15/04/2026. O nó nativo recebe `426` e não
publica. Chamando a API direto, controlamos a versão e o `altText`.
