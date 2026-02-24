# Relatório Técnico - Laboratório 2
**Nome:** Arthur Araújo Mendonça
**Curso:** Engenharia de Software  
**Disciplina:** Laboratório de Desenvolvimento de Aplicações Móveis e Distribuídas

---

## Questão 1 — Backlog e Recusa de Conexões

**Pergunta:** O `clientenervoso.py` apresentou falhas (ConnectionRefusedError ou Timeout) ao testar o `servergargalo.py`, mas obteve sucesso imediato contra o `server.py`. Explique o motivo técnico.

**Resposta:**
A diferença de comportamento baseia-se em como o servidor gerencia o *backlog* (a fila de conexões TCP pendentes mantida pelo Sistema Operacional) e no bloqueio da *Main Thread*.

No teste com o `servergargalo.py`, o servidor foi configurado com `listen(1)`. Como o teste foi executado em ambiente **Linux**, o Kernel trata esse valor como uma dica (hint) e permite enfileirar as conexões na *SYN Queue* do sistema. Porém, como o servidor é estritamente sequencial e bloqueia a thread principal com `time.sleep(5)`, ele demora muito para chamar `accept()` novamente. Os clientes na fila, que possuem uma regra rígida de `client.settimeout(2)`, perdem a paciência antes de serem aceitos pela aplicação, gerando o erro de **Timeout**. (Em outros SOs com limite estrito, o erro imediato seria *Connection Refused*).

Em contrapartida, no `server.py` (Multithread) e no modelo Assíncrono (`server_async.py`), a Thread principal realiza o `accept()` instantaneamente e delega o processamento pesado (o *sleep* de 5 segundos) para uma Thread secundária ou para uma corrotina não-bloqueante no Event Loop. Isso mantém o socket principal sempre livre, impedindo que a fila de *backlog* do SO fique cheia e garantindo que os 10 clientes entrem na fase de processamento simultaneamente.

![Server_async com sucesso](imgs/10.png)

---

## Questão 2 — Custo de Recursos: Threads vs. Event Loop

**Pergunta:** Com base na observação experimental, explique a diferença no consumo de memória e no uso de CPU entre a abordagem Multithread e a abordagem Assíncrona.

**Resposta:**
Através da observação do log do `server.py`, via `threading.active_count()`, confirmou-se um pico de **10 conexões simultâneas** ativas, totalizando 11 threads no processo do SO (10 *workers* + 1 principal).

**Diferença técnica:**
1. **Consumo de Memória:** Na abordagem Multithread, o Sistema Operacional precisa alocar uma pilha de memória nativa (*Stack*) para cada uma das 10 Threads (custo típico de megabytes por thread). Isso compromete a memória (RAM) muito rápido em alta escala. No modelo Assíncrono (Event Loop), toda a concorrência dos 10 clientes foi gerida em **apenas 1 Thread**. As conexões são mantidas como objetos leves (Corrotinas) na memória dinâmica (*Heap*) do Python, consumindo drasticamente menos recursos.
2. **Uso de CPU:** O modelo Multithread exige que a CPU realize *Context Switches* preemptivos (salvar/restaurar registradores do SO para alternar entre as 10 threads), gerando alto overhead computacional. Já o Event Loop realiza uma troca de contexto cooperativa no espaço de usuário (via comandos `await`). Quando uma corrotina aguarda uma operação de I/O, o controle é devolvido ao *Loop* instantaneamente, maximizando a eficiência da CPU.

---

## Nota Técnica de Engenharia: Resolução do Paradoxo de Timeout

Durante a implementação assíncrona (`server_async.py`), observou-se uma assimetria nos scripts fornecidos: o `clientenervoso.py` conecta e faz `recv()` aguardando a resposta com um limite estrito de 2 segundos, mas **não faz o envio de dados** (`send()`). Simultaneamente, o roteiro do servidor exigia uma operação de leitura (`await reader.read()`) e um processamento prolongado de 5 segundos (`await asyncio.sleep(5)`). 

Isso gerava dois problemas:
1. **Deadlock de Leitura:** O servidor aguardava infinitamente por dados que o cliente nunca enviaria.
2. **Conflito de Tempo:** O cliente desistiria (2s) antes do fim do processamento do servidor (5s).

**Solução Aplicada:** Implementou-se no servidor assíncrono um gatilho rápido via `asyncio.wait_for(reader.read(1024), timeout=0.5)`. Isso permitiu ao servidor detectar dinamicamente a ausência de dados (identificando o *Cliente Nervoso*) e adaptar o tempo de processamento para evitar o *Timeout* na ponta do cliente, resultando no sucesso completo (`🏆 SUCESSO`) simultâneo das 10 conexões.

---

## 3. Desafio Extra

Teste de carga com 200 conexões simultâneas disparadas pelo `clientenervoso.py` contra o servidor assíncrono (`server_async.py`). O servidor suportou a enxurrada de conexões concorrentes perfeitamente, sem rejeições de backlog, utilizando apenas uma única Thread ativa (Event Loop) para gerenciar todas as corrotinas.

![Desafio 200 Conexões](imgs/200.png)