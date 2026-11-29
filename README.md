CALIBRADOR DE CONTROLE  V1.0
============================
Corrige gatilho (RT/LT) que nao chega a 100% e analogico que nao vai ate o fim,
em qualquer jogo (GTA V, Roblox...), criando um controle virtual ja corrigido.
 
Este repositorio traz o CODIGO. Para usar, voce primeiro CRIA o instalador (.exe) no seu
proprio PC, seguindo o passo a passo abaixo. Leva poucos minutos e so precisa ser feito uma vez.
 
 
=========================================================
COMO CRIAR O INSTALADOR (passo a passo)
=========================================================
Precisa de: Windows 10/11 e internet.
 
PASSO 1 - Baixar o projeto
  - Nesta pagina do GitHub, clique no botao verde "Code" e depois em "Download ZIP".
  - Clique com o botao direito no ZIP baixado e escolha "Extrair tudo".
  - Abra a pasta extraida. Voce deve ver o arquivo CRIAR_INSTALADOR.bat e a pasta src.
 
PASSO 2 - Instalar o Python (se ainda nao tiver)
  - Baixe em https://www.python.org/downloads/
  - Na primeira tela da instalacao, MARQUE a caixinha "Add Python to PATH" (muito importante).
  - Clique em "Install Now" e espere terminar.
  - Dica: para saber se ja tem, abra o Menu Iniciar, digite "cmd", abra e escreva: python --version
 
PASSO 3 - Criar o instalador
  - De dois cliques em CRIAR_INSTALADOR.bat.
  - Uma janela preta vai mostrar as etapas [1/5] a [5/5]. Pode demorar alguns minutos.
    Nao feche a janela. E normal aparecerem muitas linhas de texto.
  - No final aparece "PRONTO!".
 
PASSO 4 - Pegar o resultado
  - Na mesma pasta vai aparecer o arquivo:
        Instalador_CalibradorControle_V1.0.exe
  - Esse arquivo unico e o instalador final. Pode apagar o resto se quiser, ou guardar o
    arquivo para enviar para outras pessoas.
 
SE DER ERRO
  - "Python nao encontrado": refaca o Passo 2 marcando "Add Python to PATH" e rode de novo.
  - Erro de internet/pip: confira sua conexao e rode o CRIAR_INSTALADOR.bat de novo.
  - Aviso "nao baixei ViGEmBus/HidHide" na etapa 2: pode ignorar. O instalador baixa os
    drivers na hora de instalar (so vai precisar de internet nesse momento).
  - O antivirus apagou ou reclamou do .exe: e falso positivo comum em programas feitos em
    Python. Permita o arquivo (ou adicione a pasta nas excecoes) e rode de novo.
  - Outro erro: tire um print da janela preta e peca ajuda.
 
 
=========================================================
COMO INSTALAR (em qualquer PC com Windows)
=========================================================
  1. De dois cliques em Instalador_CalibradorControle_V1.0.exe e aceite o pedido de administrador.
  2. Deixe marcado "Criar atalho na Area de Trabalho" e "Instalar drivers necessarios".
  3. Clique em Instalar. Ele:
       - copia o programa para C:\Program Files\Calibrador de Controle
       - cria o atalho na Area de Trabalho e no Menu Iniciar
       - instala os drivers ViGEmBus e HidHide se faltarem
       - registra o desinstalador em Configuracoes > Aplicativos
  4. Se aparecer "REINICIE O PC", reinicie antes de usar.
 
 
=========================================================
COMO USAR
=========================================================
  1. Conecte o controle e abra o atalho "Calibrador de Controle" (sempre abre como Administrador).
  2. Clique em "CALIBRAR TUDO (automatico)":
       - Gatilhos: aperte LT e RT ate o fundo e SOLTE por completo, 8 vezes cada.
       - Analogicos: solte por 1,5 s e depois gire os DOIS em circulo, devagar, ate a borda, por 10 s.
  3. Clique em "ATIVAR controle corrigido nos jogos" e SO ENTAO abra o jogo.
     Deixe o programa aberto enquanto joga.
  4. "Restaurar padrao" apaga a calibracao. "DESATIVAR" devolve o controle normal aos jogos.
 
 
=========================================================
DESINSTALAR
=========================================================
  Configuracoes do Windows > Aplicativos > Calibrador de Controle > Desinstalar
  (ou Menu Iniciar > Desinstalar Calibrador de Controle).
 
 
OBSERVACOES
  - Funciona com controles XInput (Xbox 360/One e a maioria dos controles em modo Xbox).
  - Controles genericos so DirectInput (sem modo X) nao sao lidos pelo programa.
  - Se o gatilho estiver quebrado de vez (nao passa de ~30%), a calibracao nao compensa.
  - A calibracao fica salva em %APPDATA%\CalibradorControle\perfil.json
 
