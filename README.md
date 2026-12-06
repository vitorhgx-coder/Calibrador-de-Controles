# 🎮 Calibrador de Controle

Programa para **Windows** que conserta controles com defeito — gatilho (LT/RT) que não chega a 100% ou analógico que não vai até a borda — **sem precisar comprar um controle novo**. A correção vale em qualquer jogo (GTA V, Roblox, etc.), porque o programa entrega ao jogo um **controle virtual já corrigido**.

> **Versão atual: 1.1.1** · Windows 10/11 · controles XInput (Xbox 360/One e a maioria dos controles em modo Xbox)

---

## O problema

- O gatilho RT só chega a ~60% mesmo apertando até o fundo.
- O analógico não vai até a borda, então o personagem nunca anda/acelera no máximo.
- Controle novo nem sempre é opção. 

## Como funciona

```
Controle real ──► Calibrador (lê e corrige) ──► Controle virtual ──► Jogo
```

1. O programa lê o seu controle (XInput) e **mede** apertos e giros reais.
2. Calcula uma **média segura**, levando em conta a instabilidade do controle, para que até os apertos mais fracos cheguem a 100%.
3. Envia os valores corrigidos para um **controle Xbox 360 virtual** ([ViGEmBus](https://github.com/nefarius/ViGEmBus)).
4. Esconde **apenas o original do controle escolhido** ([HidHide](https://github.com/nefarius/HidHide)), para o jogo não enxergar dois controles. O esconder só dura enquanto a correção estiver ativa.

## Recursos

- 🔎 **Identificador de controles**: lista os controles conectados (modelo, fabricante e ID) e você **escolhe qual corrigir**. O botão **Vibrar** mostra qual é qual.
- 🤖 **Calibração automática** de gatilhos (8 apertos) e analógicos (girar até a borda), com relatório do que foi corrigido.
- 💾 **Um perfil por controle**: cada modelo guarda a própria calibração.
- 🎯 **Esconde só o controle escolhido**, nunca todos, e só com a correção ativa.
- 🛟 **Proteções**: o original volta ao fechar o programa, e um ajudante em segundo plano desfaz o esconder se o programa for fechado à força ou travar. Há também o botão **Liberar controle original**.
- ↩️ **Restaurar padrão** apaga a calibração do controle escolhido.
- 🛡️ Sempre abre como **Administrador** (necessário para o controle virtual e o HidHide).
- 📦 **Instalador único** (`.exe`): copia o programa, cria atalhos, instala os drivers que faltarem e registra o desinstalador no Windows.

## Requisitos

- Windows 10 ou 11
- Controle **XInput** conectado (veja [Limitações](#limitações))
- Para **gerar** o instalador: Python 3 e internet (só nessa etapa)

## Instalação

### Opção A — instalador pronto (recomendado)
Baixe o `Instalador_CalibradorControle_V1.1.1.exe` na página de **[Releases](../../releases)** deste repositório e execute (aceite o pedido de administrador). Se aparecer "reinicie o PC", reinicie antes de usar.

### Opção B — criar o instalador você mesmo
1. Clique em **Code › Download ZIP** neste repositório e extraia a pasta.
2. Instale o **Python** em <https://www.python.org/downloads/> marcando **“Add Python to PATH”**.
3. Dê dois cliques em **`CRIAR_INSTALADOR.bat`** e aguarde o **PRONTO!** (alguns minutos; precisa de internet).
4. Na mesma pasta surge o **`Instalador_CalibradorControle_V1.1.1.exe`**. Execute-o.

O instalador:
- copia o programa para `C:\Program Files\Calibrador de Controle`;
- cria atalho na **Área de Trabalho** (opcional) e no **Menu Iniciar**;
- instala **ViGEmBus** e **HidHide** se faltarem (embutidos no instalador; se não estiverem, ele baixa);
- registra o desinstalador em *Configurações › Aplicativos*.

> Se o antivírus reclamar do `.exe`, é um falso positivo comum em programas feitos em Python (PyInstaller). Permita o arquivo.

## Como usar

1. Conecte o controle e abra **Calibrador de Controle** pelo atalho.
2. **Escolha o controle** na lista. Se tiver mais de um, use **Vibrar** para identificar.
3. Clique em **CALIBRAR TUDO (automático)**:
   - **Gatilhos:** aperte LT e RT até o fundo e **solte por completo**, 8 vezes cada.
   - **Analógicos:** solte por 1,5 s e depois gire os **dois** em círculo, devagar, até a borda, por 10 s.
4. Clique em **ATIVAR controle corrigido nos jogos**.
5. **Só então abra o jogo** e deixe o programa aberto enquanto joga. (Se o jogo já estava aberto, feche e abra de novo.)
6. Ao terminar, clique em **DESATIVAR** ou feche o programa: o controle original volta ao normal.

## Solução de problemas

| Situação | O que fazer |
|---|---|
| O jogo ainda mostra o defeito | Veja se o HidHide está instalado e se o PC foi reiniciado; mantenha marcada a caixa “Esconder só o original deste controle”. No Steam, desative o *Steam Input* para o jogo. |
| O controle original “sumiu” dos jogos | Clique em **Liberar controle original**. Ou abra o *HidHide Configuration Client*, desmarque o controle e desligue “Ativar ocultação de dispositivos”. |
| Aviso de que há controles idênticos | O programa não consegue diferenciar dois controles do mesmo modelo. Se escondeu o errado, desative, escolha o outro e ative de novo. |
| “Não consegui criar o controle virtual” | O driver ViGEmBus não está instalado/ativo. Reinstale pelo instalador e reinicie o PC. |
| O controle não aparece na lista | Ele precisa ser XInput. Veja [Limitações](#limitações). |
| Antivírus bloqueou o `.exe` | Falso positivo comum; permita o arquivo ou adicione a pasta às exceções. |

## Limitações

- **Só Windows** e **só controles XInput**. Controles que o Windows trata como DirectInput/genéricos (sem modo Xbox) não são lidos. Muitos controles de PlayStation e Switch não aparecem, a menos que estejam em modo XInput ou usem outro programa para emulá-lo.
- Se o gatilho estiver **quebrado de vez** (não passa de ~30%), a calibração não compensa.
- Dois controles do **mesmo modelo** podem ser confundidos na hora de esconder o original.
- Jogos com anti-cheat podem não aceitar drivers de controle virtual; teste em modo offline primeiro.
- Se o PC desligar de repente com a correção ativa, o controle pode continuar escondido até você abrir o programa de novo ou usar **Liberar controle original**.

## Desinstalar

*Configurações do Windows › Aplicativos › Calibrador de Controle › Desinstalar* (ou Menu Iniciar › *Desinstalar Calibrador de Controle*). Os drivers ViGEmBus e HidHide são mantidos, pois outros programas podem usá-los.

## Estrutura do projeto

```
CRIAR_INSTALADOR.bat       cria o Instalador_CalibradorControle_V1.1.1.exe (um clique)
src/controle_calibrador.py programa principal (leitura, calibração, controle virtual, interface)
src/instalador.py          instalador e desinstalador
src/preparar.py            baixa os drivers para embutir no instalador
src/icone.ico              ícone
```

Os dados do usuário ficam em `%APPDATA%\CalibradorControle` (`perfil.json` com a calibração de cada controle).

### Para quem mantém o repositório
Não suba o `.exe` no código: o instalador passa de 25 MB. Publique-o em **Releases** (limite de 2 GB por arquivo). O `.gitignore` já ignora os arquivos gerados.

## Histórico de versões

### 1.1.1
- **Corrigido:** erro ao abrir o programa (`property 'ident' of 'Engine' object has no setter`).

### 1.1
- **Novo:** identificador de controles com escolha de qual corrigir (modelo, fabricante, ID) e botão **Vibrar**.
- **Novo:** um perfil de calibração por controle (a calibração da V1.0 é aproveitada uma vez).
- **Mudou:** o HidHide esconde **somente o controle escolhido**, e só enquanto a correção está ativa (antes escondia todos os controles de jogo).
- **Mudou:** o HidHide só é desligado se não sobrar nenhum outro dispositivo escondido por você.
- **Novo:** ajudante em segundo plano que desfaz o esconder se o programa for fechado à força; botão **Liberar controle original**.
- Interface reorganizada em duas colunas.

### 1.0
- Primeira versão: calibração automática de gatilhos e analógicos, controle virtual, instalador único com atalhos.

## Créditos

Usa os projetos de código aberto [ViGEmBus](https://github.com/nefarius/ViGEmBus) e [HidHide](https://github.com/nefarius/HidHide) (Nefarius) e a biblioteca Python [vgamepad](https://github.com/yannbouteiller/vgamepad). Cada um tem a sua própria licença e é instalado/usado separadamente.
