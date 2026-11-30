#!/usr/bin/env python3
"""
Constrói (ou atualiza) o workflow "Personal Linked In" no n8n via API pública.

Uso:
    python3 n8n/build_workflow.py --dry-run      # só gera n8n/workflow.json
    python3 n8n/build_workflow.py                # gera e envia para o n8n

Por que HTTP Request em vez do nó nativo do LinkedIn:
    o n8n 2.7.5 fixa o header `LinkedIn-Version: 202504`, aposentado pelo
    LinkedIn em 15/04/2026 (erro 426 NONEXISTENT_VERSION). Chamando a API
    direto, nós controlamos a versão, o altText e as mensagens de erro.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import urllib.request
import uuid

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent

WORKFLOW_ID = "Bq0YFNtW2ELn8xnO"
NOME = "Personal Linked In"

# ── parâmetros que o usuário vai ajustar ────────────────────────────────────
REPO_RAW = "https://raw.githubusercontent.com/profmsouzaoficial/linkedin-biografia/main"
WHATSAPP = "5533987064570"          # DDI+DDD+número, só dígitos
INSTANCIA_EVOLUTION = "visucar"
LINKEDIN_VERSION = "202611"          # versão corrente da API em nov/2026
CRED_EVOLUTION = {"id": "4W9amnGlh0twjIeO", "name": "Evolution account"}


def nid() -> str:
    return str(uuid.uuid4())


def no(nome, tipo, versao, pos, params, **extra):
    d = {"parameters": params, "type": tipo, "typeVersion": versao,
         "position": list(pos), "id": nid(), "name": nome}
    d.update(extra)
    return d


def code(nome, pos, js, modo="runOnceForAllItems"):
    return no(nome, "n8n-nodes-base.code", 2, pos,
              {"jsCode": js.strip() + "\n", "mode": modo})


# ── código dos nós Code ────────────────────────────────────────────────────
JS_PLANEJAR = """
// Escolhe o próximo capítulo da série. O estado vive no staticData do workflow.
const state = $getWorkflowStaticData('global');
const cfg = $('Config').first().json;
const dados = $input.first().json;
const posts = (dados.posts || []).slice().sort((a, b) => a.n - b.n);
const total = posts.length;

state.proximo = state.proximo || 1;
state.publicado = state.publicado || 0;

// Override manual: preencha "forcarCapitulo" no nó Config para pular ou repetir.
// Vale uma vez só — depois disso a série retoma de onde parou.
const forcar = parseInt(cfg.forcarCapitulo, 10);
if (!isNaN(forcar) && forcar > 0 && state.ultimoForcado !== forcar) {
  state.proximo = forcar;
  state.ultimoForcado = forcar;
}

// Série concluída: sem itens, o fluxo termina aqui sem mandar mensagem.
if (state.publicado >= total) return [];

const post = posts.find(p => p.n === state.proximo) || posts[0];
const legenda = post.legenda.trim() + '\\n\\n' + post.hashtags.trim();
// texto integral: a aprovação só faz sentido se ele puder ler tudo
const preview = legenda;

return [{
  json: {
    modo: 'aprovar',
    n: post.n,
    total,
    periodo: post.periodo,
    titulo: post.titulo,
    instituicao: post.instituicao,
    local: post.local,
    imagem: post.imagem,
    legenda,
    preview,
    altText: post.titulo + ' — ' + post.instituicao,
    caracteres: legenda.length,
    fonteLattes: post.fonte_lattes || '',
  },
}];
"""

JS_DUPLICIDADE = """
// Guarda contra clique duplo no link de aprovação: só publica se o capítulo
// ainda não foi publicado por outra execução.
const state = $getWorkflowStaticData('global');
const plano = $('Planejar capitulo').first().json;
const publicado = state.publicado || 0;
return [{
  json: {
    ...plano,
    publicado,
    podePublicar: plano.n > publicado,
  },
}];
"""

JS_REGISTRAR = """
// Avança o ponteiro da série só depois do POST bem-sucedido.
const state = $getWorkflowStaticData('global');
const plano = $('Planejar capitulo').first().json;
const resp = $input.first().json || {};
const headers = resp.headers || {};
const urn = headers['x-restli-id'] || headers['X-Restli-Id'] || null;

state.publicado = plano.n;
state.proximo = plano.n + 1;
state.ultimaPublicacao = new Date().toISOString();

return [{
  json: {
    n: plano.n,
    total: plano.total,
    titulo: plano.titulo,
    periodo: plano.periodo,
    urn,
    proximo: state.proximo,
    quando: state.ultimaPublicacao,
  },
}];
"""

JS_NADA = """
// Reúne os dois caminhos de "não publicou": rejeição e clique duplicado.
const plano = $('Planejar capitulo').first().json;
const state = $getWorkflowStaticData('global');
const atual = state.publicado || 0;
const motivo = atual >= plano.n ? 'ja estava publicado' : 'rejeitado por você';
return [{ json: { ...plano, motivo, publicado: atual } }];
"""


def construir() -> dict:
    nos: list[dict] = []

    # 1 ─ gatilho semanal (mantém o id original do workflow)
    nos.append({
        "parameters": {"rule": {"interval": [{"field": "weeks", "triggerAtDay": [1],
                                              "triggerAtHour": 8}]}},
        "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.3,
        "position": [0, 0], "id": "5695bd27-ffbf-41aa-a751-94c479857e5b",
        "name": "Schedule Trigger",
    })

    # 2 ─ configuração
    nos.append(no("Config", "n8n-nodes-base.set", 3.4, [220, 0], {
        "assignments": {"assignments": [
            {"id": nid(), "name": "repoRaw", "value": REPO_RAW, "type": "string"},
            {"id": nid(), "name": "whatsapp", "value": WHATSAPP, "type": "string"},
            {"id": nid(), "name": "instancia", "value": INSTANCIA_EVOLUTION, "type": "string"},
            {"id": nid(), "name": "linkedinVersion", "value": LINKEDIN_VERSION, "type": "string"},
            {"id": nid(), "name": "forcarCapitulo", "value": "", "type": "string"},
        ]},
        "options": {},
    }))

    # 3 ─ conteúdo
    nos.append(no("Buscar posts", "n8n-nodes-base.httpRequest", 4.2, [440, 0], {
        "url": "={{ $json.repoRaw }}/conteudo/posts.json",
        "options": {"response": {"response": {"responseFormat": "json"}}},
    }))

    # 4 ─ próximo capítulo
    nos.append(code("Planejar capitulo", [660, 0], JS_PLANEJAR))

    # 5 ─ texto da mensagem de aprovação (é aqui que se ajusta o tom do pedido)
    nos.append(no("Montar mensagem", "n8n-nodes-base.set", 3.4, [880, 0], {
        "assignments": {"assignments": [
            {"id": nid(), "name": "texto", "type": "string", "value":
             "=*Capítulo {{ $json.n }}/{{ $json.total }} — {{ $json.periodo }}*\n"
             "{{ $json.titulo }}\n"
             "_{{ $json.instituicao }}_\n\n"
             "{{ $json.preview }}\n\n"
             "━━━━━━━━━━━━━━\n"
             "*✅ Aprovar e publicar:*\n{{ $execution.resumeUrl }}?decisao=aprovar\n\n"
             "*⏸️ Segurar este capítulo:*\n{{ $execution.resumeUrl }}?decisao=rejeitar\n\n"
             "_Se você não responder, na próxima segunda eu volto a te chamar com o mesmo capítulo._"},
        ]},
        "options": {},
    }))

    # 6 ─ pedido de aprovação
    nos.append(no("Enviar aprovacao", "n8n-nodes-base.evolutionApi", 1, [1100, 0], {
        "resource": "messages-api", "operation": "send-text",
        "instanceName": "={{ $('Config').first().json.instancia }}",
        "remoteJid": "={{ $('Config').first().json.whatsapp }}",
        "messageText": "={{ $json.texto }}",
        "options_message": {},
    }, credentials={"evolutionApi": CRED_EVOLUTION}))

    # 7 ─ espera o clique
    nos.append(no("Aguardar aprovacao", "n8n-nodes-base.wait", 1.1, [1320, 0],
                  {"resume": "webhook", "options": {}}, webhookId=nid()))

    # 8 ─ aprovado?
    nos.append(no("Aprovado", "n8n-nodes-base.if", 2.2, [1540, 0], {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose",
                        "version": 2},
            "conditions": [{
                "id": nid(),
                "leftValue": "={{ String(($json.query && $json.query.decisao) || $json.decisao || 'indefinido') }}",
                "rightValue": "aprovar",
                "operator": {"type": "string", "operation": "equals", "name": "filter.operator.equals"},
            }],
            "combinator": "and",
        },
        "options": {},
    }))

    # 9 ─ guarda de duplicidade
    nos.append(code("Checar duplicidade", [1760, -120], JS_DUPLICIDADE))

    # 10 ─ pode publicar?
    nos.append(no("Pode publicar", "n8n-nodes-base.if", 2.2, [1980, -120], {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose",
                        "version": 2},
            "conditions": [{
                "id": nid(), "leftValue": "={{ $json.podePublicar }}",
                "rightValue": "", "operator": {"type": "boolean", "operation": "true",
                                               "singleValue": True},
            }],
            "combinator": "and",
        },
        "options": {},
    }))

    # 11 ─ quem sou eu no LinkedIn (URN da pessoa)
    nos.append(no("Meu perfil LinkedIn", "n8n-nodes-base.httpRequest", 4.2, [2200, -120], {
        "url": "https://api.linkedin.com/v2/userinfo",
        "authentication": "predefinedCredentialType",
        "nodeCredentialType": "linkedInOAuth2Api",
        "options": {},
    }))

    # 12 ─ abre o upload da imagem
    nos.append(no("Iniciar upload", "n8n-nodes-base.httpRequest", 4.2, [2420, -120], {
        "method": "POST",
        "url": "https://api.linkedin.com/rest/images?action=initializeUpload",
        "authentication": "predefinedCredentialType",
        "nodeCredentialType": "linkedInOAuth2Api",
        "sendHeaders": True,
        "headerParameters": {"parameters": [
            {"name": "LinkedIn-Version", "value": "={{ $('Config').first().json.linkedinVersion }}"},
            {"name": "X-Restli-Protocol-Version", "value": "2.0.0"},
        ]},
        "sendBody": True,
        "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ initializeUploadRequest: { owner: 'urn:li:person:' + $json.sub } }) }}",
        "options": {"response": {"response": {"responseFormat": "json"}}},
    }))

    # 13 ─ baixa os bytes do cartão
    nos.append(no("Buscar imagem", "n8n-nodes-base.httpRequest", 4.2, [2640, -120], {
        "url": "={{ $('Config').first().json.repoRaw }}/imagens/{{ $('Planejar capitulo').first().json.imagem }}",
        "options": {"response": {"response": {"responseFormat": "file"}}},
    }))

    # 14 ─ envia os bytes para a URL pré-assinada (sem Authorization!)
    nos.append(no("Enviar bytes", "n8n-nodes-base.httpRequest", 4.2, [2860, -120], {
        "method": "PUT",
        "url": "={{ $('Iniciar upload').first().json.value.uploadUrl }}",
        "sendBody": True,
        "contentType": "binaryData",
        "inputDataFieldName": "data",
        "options": {"response": {"response": {"responseFormat": "text",
                                              "outputPropertyName": "uploadStatus"}}},
    }))

    # 15 ─ publica
    nos.append(no("Publicar post", "n8n-nodes-base.httpRequest", 4.2, [3080, -120], {
        "method": "POST",
        "url": "https://api.linkedin.com/rest/posts",
        "authentication": "predefinedCredentialType",
        "nodeCredentialType": "linkedInOAuth2Api",
        "sendHeaders": True,
        "headerParameters": {"parameters": [
            {"name": "LinkedIn-Version", "value": "={{ $('Config').first().json.linkedinVersion }}"},
            {"name": "X-Restli-Protocol-Version", "value": "2.0.0"},
        ]},
        "sendBody": True,
        "specifyBody": "json",
        "jsonBody": (
            "={{ JSON.stringify({"
            " author: 'urn:li:person:' + $('Meu perfil LinkedIn').first().json.sub,"
            " commentary: $('Planejar capitulo').first().json.legenda,"
            " visibility: 'PUBLIC',"
            " distribution: { feedDistribution: 'MAIN_FEED', targetEntities: [], thirdPartyDistributionChannels: [] },"
            " content: { media: { id: $('Iniciar upload').first().json.value.image,"
            " altText: $('Planejar capitulo').first().json.altText } },"
            " lifecycleState: 'PUBLISHED',"
            " isReshareDisabledByAuthor: false"
            " }) }}"
        ),
        "options": {"response": {"response": {"responseFormat": "text",
                                              "outputPropertyName": "corpo",
                                              "fullResponse": True}}},
    }))

    # 16 ─ avança o estado
    nos.append(code("Registrar publicacao", [3300, -120], JS_REGISTRAR))

    # 17 ─ confirma no zap
    nos.append(no("Avisar publicado", "n8n-nodes-base.evolutionApi", 1, [3520, -120], {
        "resource": "messages-api", "operation": "send-text",
        "instanceName": "={{ $('Config').first().json.instancia }}",
        "remoteJid": "={{ $('Config').first().json.whatsapp }}",
        "messageText": ("=✅ *No ar.* Capítulo {{ $json.n }}/{{ $json.total }} — {{ $json.titulo }}\n"
                        "Próximo da fila: capítulo {{ $json.proximo }}."),
        "options_message": {},
    }, credentials={"evolutionApi": CRED_EVOLUTION}))

    # 18 ─ nada publicado
    nos.append(code("Registrar nada", [1760, 160], JS_NADA))

    nos.append(no("Avisar nada", "n8n-nodes-base.evolutionApi", 1, [1980, 160], {
        "resource": "messages-api", "operation": "send-text",
        "instanceName": "={{ $('Config').first().json.instancia }}",
        "remoteJid": "={{ $('Config').first().json.whatsapp }}",
        "messageText": ("=⏸️ Capítulo {{ $json.n }}/{{ $json.total }} não foi publicado ({{ $json.motivo }}).\n"
                        "Na próxima segunda volto a propor o mesmo capítulo — a série nunca pula etapa."),
        "options_message": {},
    }, credentials={"evolutionApi": CRED_EVOLUTION}))

    conexoes = {
        "Schedule Trigger": {"main": [[{"node": "Config", "type": "main", "index": 0}]]},
        "Config": {"main": [[{"node": "Buscar posts", "type": "main", "index": 0}]]},
        "Buscar posts": {"main": [[{"node": "Planejar capitulo", "type": "main", "index": 0}]]},
        "Planejar capitulo": {"main": [[{"node": "Montar mensagem", "type": "main", "index": 0}]]},
        "Montar mensagem": {"main": [[{"node": "Enviar aprovacao", "type": "main", "index": 0}]]},
        "Enviar aprovacao": {"main": [[{"node": "Aguardar aprovacao", "type": "main", "index": 0}]]},
        "Aguardar aprovacao": {"main": [[{"node": "Aprovado", "type": "main", "index": 0}]]},
        "Aprovado": {"main": [
            [{"node": "Checar duplicidade", "type": "main", "index": 0}],
            [{"node": "Registrar nada", "type": "main", "index": 0}],
        ]},
        "Checar duplicidade": {"main": [[{"node": "Pode publicar", "type": "main", "index": 0}]]},
        "Pode publicar": {"main": [
            [{"node": "Meu perfil LinkedIn", "type": "main", "index": 0}],
            [{"node": "Registrar nada", "type": "main", "index": 0}],
        ]},
        "Meu perfil LinkedIn": {"main": [[{"node": "Iniciar upload", "type": "main", "index": 0}]]},
        "Iniciar upload": {"main": [[{"node": "Buscar imagem", "type": "main", "index": 0}]]},
        "Buscar imagem": {"main": [[{"node": "Enviar bytes", "type": "main", "index": 0}]]},
        "Enviar bytes": {"main": [[{"node": "Publicar post", "type": "main", "index": 0}]]},
        "Publicar post": {"main": [[{"node": "Registrar publicacao", "type": "main", "index": 0}]]},
        "Registrar publicacao": {"main": [[{"node": "Avisar publicado", "type": "main", "index": 0}]]},
        "Registrar nada": {"main": [[{"node": "Avisar nada", "type": "main", "index": 0}]]},
    }

    return {
        "name": NOME,
        "nodes": nos,
        "connections": conexoes,
        # a API pública valida `settings` com schema estrito: só executionOrder passa.
        # binaryMode/availableInMCP são definidos pela UI e preservados no merge.
        "settings": {"executionOrder": "v1"},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    wf = construir()
    destino = AQUI / "workflow.json"
    destino.write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ {len(wf['nodes'])} nós → {destino}")

    if args.dry_run:
        return 0

    base = os.environ.get("N8N_API_URL", "").rstrip("/")
    chave = os.environ.get("N8N_API_KEY", "")
    if not base or not chave:
        print("✗ defina N8N_API_URL e N8N_API_KEY (source .secrets/n8n.env)", file=sys.stderr)
        return 1

    corpo = json.dumps(wf, ensure_ascii=False).encode()
    req = urllib.request.Request(
        f"{base}/api/v1/workflows/{WORKFLOW_ID}", data=corpo, method="PUT",
        headers={"X-N8N-API-KEY": chave, "Content-Type": "application/json",
                 "accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            resp = json.load(r)
        print(f"✓ enviado — {len(resp.get('nodes', []))} nós, updatedAt={resp.get('updatedAt')}")
    except urllib.error.HTTPError as e:  # type: ignore[attr-defined]
        print(f"✗ HTTP {e.code}: {e.read().decode()[:600]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
