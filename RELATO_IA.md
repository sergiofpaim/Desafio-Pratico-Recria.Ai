# RELATO_IA

## 1) Ferramentas de IA utilizadas e em quais partes

Usei **ChatGPT**, como apoio de execução e revisão final.

Partes em que usei:

- confirmar detalhes de configuração de ambiente (ex.: comandos e ordem de execução para Docker Compose e FastAPI);
- ajudar na montagem do `docker-compose.yml`;
- ajudar na estruturação inicial dos testes com `pytest`;
- revisar texto do README para deixar instruções mais claras;
- ajudar a estruturar o arquivo de logs estruturados em `app/infra/logging_config.py`;
- checar se os requisitos do desafio estavam totalmente cobertos.

Partes que **não** deleguei para IA:

- definição da arquitetura da API;
- implementação principal dos endpoints, regras de idempotência e fluxo de retry;
- escrita e ajuste dos testes.

## 2) Prompts

### Prompt 1

"Estou usando FastAPI com PostgreSQL no Docker. Qual a melhor forma de configurar `docker compose up` para subir API + banco no mesmo comando?"

**Por que foi bom:** ajudou a validar o fluxo de execução local e evitar erro de conectividade entre containers.

### Prompt 2

"Revise este trecho de README e sugira melhorias de clareza para os passos de setup e execução."

**Por que foi bom:** melhorou a objetividade da documentação sem alterar o conteúdo técnico.

### Prompt 3

"Com base nesses requisitos, o que geralmente esquecem de documentar no README de um desafio backend?"

**Por que foi bom:** serviu como checklist de entrega para garantir aderência total ao enunciado.

## 3) Exemplo concreto de sugestão da IA que rejeitei/modifiquei

**Sugestão inicial da IA:** criar uma camada de `repository` dedicada para persistência, separando ainda mais acesso a dados da camada de serviço.

**O que decidi fazer:** manter a persistência direto no serviço, com SQLAlchemy, sem adicionar uma camada extra de abstração.

**Motivo da modificação:**

- o desafio tem escopo curto e não exige infraestrutura de fila;
- a implementação com `BackgroundTasks` atende ao requisito funcional de processamento assíncrono;
- reduz complexidade operacional e facilita a avaliação do código principal.

## 4) Trecho 100% autoral

Trecho escrito integralmente por mim: controller completo da API, incluindo definição das rotas, paginação e disparo do processamento assíncrono.

- **Arquivo:** `app/controller/routes.py`
- **Linhas:** 1 a 47
- **Responsabilidade do trecho:** receber requisições HTTP, validar entrada/saída via DTOs, acionar o serviço e retornar respostas dos endpoints.

## 5) Reflexão

Neste projeto, a IA ajudou principalmente na etapa de acabamento: documentação, checklist de entrega e comandos de execução.  
No código de negócio, o ganho foi menor, porque preferi implementar e revisar manualmente para manter controle das decisões.  
Em alguns momentos, as sugestões vieram mais sofisticadas do que o escopo pedia, então precisei simplificar.  
No geral, usei IA como apoio pontual, não como substituto da implementação.
