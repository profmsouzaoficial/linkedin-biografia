# Guia: criar o app do LinkedIn e conectar no n8n

> Tempo estimado: **15 a 20 minutos**. Não precisa de aprovação do LinkedIn — os dois
> produtos que usamos são de acesso automático (self-service).
>
> Faça na ordem. O passo 6 é o que costuma dar errado se for feito no automático.

---

## Antes de começar: você precisa de uma LinkedIn Page

O portal de desenvolvedores **exige** que o app esteja vinculado a uma página de empresa,
mesmo que você só vá publicar no perfil pessoal. Isso é regra do formulário, não do nosso uso.

- Já tem uma página? (a da UFJF, a do grupo de pesquisa, qualquer uma que você administre)
  Pode usar.
- Não tem? Crie uma agora, leva 3 minutos: <https://www.linkedin.com/company/setup/new/>
  Sugestão de nome: `Machine Learning Governador Valadares` — e ela ainda serve para
  divulgar o grupo de pesquisa depois.

---

## 1. Criar o app

1. Abra <https://www.linkedin.com/developers/apps/new> (logado no seu perfil).
2. Preencha:
   - **App name:** `Biografia Profissional` (ou o que preferir — é interno)
   - **LinkedIn Page:** selecione a página do passo anterior
   - **App logo:** qualquer PNG quadrado (pode ser o mesmo da página)
   - Marque o aceite do contrato de API
3. Clique em **Create app**.

## 2. Solicitar os dois produtos

Dentro do app, aba **Products**, procure e solicite **um por um**:

| Produto (nome exato na tela) | Para que serve | Aprovação |
|---|---|---|
| **Share on LinkedIn** | publicar no seu perfil pessoal (`w_member_social`) | instantânea |
| **Sign In with LinkedIn using OpenID Connect** | ler seu identificador (`openid`, `profile`, `email`) | instantânea |

Clique em **Request access** em cada um. Costuma liberar na hora; se aparecer "Pending",
recarregue a página em alguns minutos.

> ⚠️ **Não** solicite *Community Management API* nem *Marketing Developer Platform*.
> São para páginas de empresa e exigem revisão manual — não precisamos deles.

## 3. Copiar as credenciais

Aba **Auth**:

- **Client ID** → copie
- **Primary Client Secret** → clique em mostrar e copie

Guarde os dois. Você vai colar no n8n no passo 5.

## 4. Cadastrar a URL de retorno (redirect)

Ainda na aba **Auth**, em **Authorized redirect URLs for your app**, adicione **exatamente**:

```
https://n8n.sparklingtech.com.br/rest/oauth2-credential/callback
```

Regras que quebram silenciosamente:

- tem que ser `https://` — o LinkedIn recusa `http://`;
- tem que terminar em `/rest/oauth2-credential/callback` — só o domínio não serve;
- **sem barra no final**;
- é case-sensitive.

Clique em **Update** / **Add**.

## 5. Criar a credencial no n8n

No n8n: **Credentials → Create Credential → LinkedIn OAuth2 API**.

Preencha:

| Campo | Valor |
|---|---|
| Client ID | do passo 3 |
| Client Secret | do passo 3 |
| Organization Support | **OFF** ← desligue |
| Legacy | **OFF** ← desligue |

Salve. O campo **OAuth Redirect URL** mostrado pelo n8n deve ser idêntico ao do passo 4.

## 6. O detalhe que faz dar erro

Com os valores padrão, a credencial do n8n monta o escopo errado:

```
w_member_social,w_organization_social      ← ERRADO (e sem openid/profile)
```

`w_organization_social` é permissão de **página de empresa**, que seu app não tem — e o
LinkedIn devolve `unauthorized_scope_error` no consentimento, sem explicar o motivo.

Desligando **Organization Support** e **Legacy**, o escopo fica:

```
w_member_social,profile,email,openid       ← CERTO
```

Se você salvar e o n8n ainda mostrar o escopo antigo, feche e reabra a credencial.

## 7. Conectar

Clique em **Connect my account** → autorize → o n8n mostra "Account connected".

Se der erro, os três mais comuns:

| Mensagem | Causa | Correção |
|---|---|---|
| `unauthorized_scope_error` | escopo com `w_organization_social` | passo 6 |
| `redirect_uri does not match` | URL do passo 4 diferente da do n8n | copie e cole a URL que o n8n exibe |
| `invalid_client` | Client ID/Secret trocados | recopie no passo 3 |

## 8. Ligar a credencial nos nós do workflow

Abra o workflow **Personal Linked In**. Três nós usam LinkedIn:

- `Meu perfil LinkedIn`
- `Iniciar upload`
- `Publicar post`

Em cada um: no campo **Credential for LinkedIn OAuth2 API**, selecione a credencial criada.
Salve o workflow.

---

## Aviso importante: o token vence em 60 dias

O LinkedIn só emite *refresh token* para apps aprovados no Marketing Developer Platform.
Como o nosso é self-service, o token dura **60 dias** e **não renova sozinho**.

Quando vencer, o n8n vai falhar com `401 Unauthorized` no nó `Meu perfil LinkedIn`.
A correção é abrir a credencial e clicar em **Reconnect** — 30 segundos.

Deixei o lembrete assim: **anote no calendário a reconexão a cada 2 meses.** Se preferir,
eu crio uma tarefa agendada que te avisa no WhatsApp na véspera.

---

## Por que não usamos o nó nativo "LinkedIn" do n8n

O seu n8n está na versão **2.7.5**, e nessa versão o nó oficial envia o header
`LinkedIn-Version: 202504`, aposentado pelo LinkedIn em **15/04/2026**. O resultado é
`HTTP 426 NONEXISTENT_VERSION` em qualquer publicação.

A correção só chegou no n8n **2.17.3** (e dois outros bugs do nó, em 2.22 e 2.31).

Por isso o workflow chama a API do LinkedIn direto por **HTTP Request**, com a versão
`202611` fixada por nós. Vantagens além de funcionar hoje:

- controlamos o `altText` da imagem (acessibilidade — o nó nativo não expõe esse campo);
- o erro aparece com o corpo da resposta do LinkedIn, não como "node operation failed";
- não quebra de novo quando o LinkedIn aposentar a próxima versão: é trocar **um** campo
  no nó `Config`.

Se em algum momento você atualizar o n8n para ≥ 2.31, dá para voltar ao nó nativo — mas
não há ganho. Este caminho é mais estável.

---

## Referências (todas verificadas em 30/11/2026)

- Getting access to LinkedIn APIs — <https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access>
- Share on LinkedIn — <https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin>
- Sign In with LinkedIn using OpenID Connect — <https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/sign-in-with-linkedin-v2>
- Posts API — <https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api>
- Images API — <https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api>
- Migrações e datas de descontinuação — <https://learn.microsoft.com/en-us/linkedin/marketing/integrations/migrations>
- Credencial LinkedIn no n8n — <https://docs.n8n.io/integrations/builtin/credentials/linkedin/>
