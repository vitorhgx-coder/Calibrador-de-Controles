# CALIBRADOR DE CONTROLE  V1.0
============================
Corrige gatilho (RT/LT) que nao chega a 100% e analogico que nao vai ate o fim,
em qualquer jogo (GTA V, Roblox...), criando um controle virtual ja corrigido.

PARA GERAR O INSTALADOR (so uma vez, em um PC com Windows)
1. Instale o Python (https://www.python.org/downloads/) marcando "Add Python to PATH".
2. De dois cliques em CRIAR_INSTALADOR.bat e espere (precisa de internet).
3. Vai aparecer o arquivo  Instalador_CalibradorControle_V1.0.exe  nesta pasta.
   Ele e o produto final: um unico arquivo, que instala tudo. Pode enviar para outras pessoas.
   (Se o antivirus reclamar, e falso positivo comum de programas feitos em Python: permita.)

PARA INSTALAR (em qualquer PC)
1. Execute o Instalador_CalibradorControle_V1.0.exe (aceite o pedido de administrador).
2. Clique em Instalar. Ele:
   - copia o programa para C:\Program Files\Calibrador de Controle
   - cria o atalho na Area de Trabalho e no Menu Iniciar
   - instala os drivers ViGEmBus e HidHide se faltarem
   - registra o desinstalador em Configuracoes > Aplicativos
3. Se aparecer "REINICIE O PC", reinicie.

PARA USAR
1. Abra pelo atalho (ele sempre abre como Administrador).
2. "CALIBRAR TUDO (automatico)":
   gatilhos: aperte LT e RT ate o fundo e SOLTE por completo, 8 vezes cada;
   analogicos: solte 1,5 s e depois gire os DOIS em circulo, devagar, ate a borda, por 10 s.
3. "ATIVAR controle corrigido nos jogos" e SO ENTAO abra o jogo.
   Deixe o programa aberto enquanto joga.
4. "Restaurar padrao" apaga a calibracao. "DESATIVAR" devolve o controle normal.

DESINSTALAR
Configuracoes do Windows > Aplicativos > Calibrador de Controle > Desinstalar
(ou menu Iniciar > Desinstalar Calibrador de Controle).

OBSERVACOES
- Funciona com controles XInput (Xbox 360/One e a maioria dos controles em modo Xbox).
- Calibracao salva em %APPDATA%\CalibradorControle\perfil.json
