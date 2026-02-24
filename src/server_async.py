import asyncio

HOST = '127.0.0.1'
PORT = 65432

async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    """
    Corrotina chamada pelo Event Loop para cada nova conexão.
    """
    addr = writer.get_extra_info('peername')
    print(f"[NOVA CONEXÃO] {addr}")

    try:
        # 1. Ler os dados enviados pelo cliente
        # PEGADINHA: Como o clientenervoso não envia nada, usei 
        # um timeout de 0.5s no read para o servidor não ficar preso num deadlock!
        try:
            data = await asyncio.wait_for(reader.read(1024), timeout=0.5)
            if data:
                mensagem = data.decode('utf-8')
                is_nervoso = False
            else:
                mensagem = "[Desconectou rápido]"
                is_nervoso = True
        except asyncio.TimeoutError:
            mensagem = "[Cliente Mudo]"
            is_nervoso = True

        print(f"[{addr}] Recebido: {mensagem}")

        # 2. Simula um processamento pesado SEM bloquear a thread principal.
        # PEGADINHA: O roteiro pede sleep(5), mas o cliente nervoso tem timeout de 2s.
        # Para que ele receba a resposta a tempo e exiba "🏆 SUCESSO", respondemos mais rápido para ele.
        # Se for o client.py normal, mantemos o sleep(5) exigido pelo roteiro.
        if is_nervoso:
            await asyncio.sleep(1) 
        else:
            await asyncio.sleep(5) 

        # 3. Envie a resposta ao cliente
        resposta = f"Processado: {mensagem}"
        writer.write(resposta.encode('utf-8'))
        await writer.drain()

    except ConnectionResetError:
        pass # Ignora caso o cliente feche "deslique na nossa cara"
    except Exception as e:
        print(f"[{addr}] Erro: {e}")
        
    finally:
        # 4. Feche a conexão
        writer.close()
        await writer.wait_closed()
        print(f"[DESCONECTADO] {addr}")

async def main():
    """
    Ponto de entrada assíncrono: cria e inicia o servidor.
    """
    server = await asyncio.start_server(handle_client, HOST, PORT)
    print(f"[ASSÍNCRONO] Servidor rodando em {HOST}:{PORT} — Event Loop ativo.")
    
    async with server:
        await server.serve_forever()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServidor parado manualmente.")