CIDADE ALTA APP — BOT DE VINCULAÇÃO ROBLOX / DISCORD

O que faz:
- Comando /vincular ID_ROBLOX no canal configurado.
- Consulta o nome de usuário público pela API oficial de usuários do Roblox.
- Adiciona o cargo configurado.
- Tenta definir o apelido no Discord como: NickRoblox | ID
- Salva a relação em SQLite (vinculos.db).
- Impede que o mesmo ID Roblox seja vinculado a outro Discord e que o mesmo Discord vincule outro ID.
- Comando administrativo /desvincular ID_ROBLOX.

IMPORTANTE SOBRE SEGURANÇA:
Este modelo confere se o ID existe, mas NÃO prova que a pessoa controla aquela conta Roblox. Como o ID é público, alguém pode informar o ID de outra pessoa. Para uma verificação forte, adicione futuramente um código temporário mostrado dentro do jogo.

INSTALAÇÃO (Windows):
1. Instale Python 3.10 ou superior: https://www.python.org/downloads/
2. Extraia esta pasta.
3. Renomeie .env.example para .env.
4. Preencha os quatro valores do .env.
5. Abra o terminal nesta pasta e execute:
   py -m pip install -r requirements.txt
   py bot.py
6. Mantenha o programa rodando para o bot ficar online.

CONFIGURAR O BOT NO DISCORD:
1. Acesse https://discord.com/developers/applications
2. Crie uma aplicação e abra a aba Bot.
3. Crie/adicione o bot e copie o token. Nunca compartilhe esse token.
4. Em OAuth2 > URL Generator, marque bot e applications.commands.
5. Nas permissões do bot, habilite Manage Roles e Manage Nicknames (ou Manage Nicknames/Change Nickname, conforme aparecer).
6. Convide o bot ao servidor.
7. No servidor, mova o cargo do bot para cima do cargo que ele precisa entregar.
8. Ative o Modo Desenvolvedor do Discord. Clique com botão direito/pressione o canal e copie o ID; faça o mesmo com o servidor e com o cargo.
9. Coloque esses IDs no .env.

LIMITAÇÕES:
- O apelido do Discord tem limite de 32 caracteres; o bot corta o texto se ultrapassar.
- O cargo precisa estar abaixo do cargo mais alto do bot.
- O bot precisa permanecer hospedado e conectado. Fechar o terminal desliga o bot.
- O banco vinculos.db fica na pasta do programa; faça backup dele.
- Se usar hospedagem, envie os arquivos e configure as variáveis de ambiente no painel da hospedagem, sem publicar o token.
