<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/freefall-logo-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/freefall-logo-light.png">
    <img src="assets/freefall-logo-light.png" alt="Freefall" width="320">
  </picture>
</h1>

<p align="center"><b>Talk, it clicks — with Grok.</b><br>Fale, ele clica — com o Grok.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Grok-xAI%20native-111111?style=for-the-badge&logo=x&logoColor=white" alt="Native xAI Grok provider">
  <img src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge" alt="License: MIT">
  <img src="https://img.shields.io/badge/macOS-14%2B-black?style=for-the-badge&logo=apple&logoColor=white" alt="macOS 14 or later">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11 or newer">
  <img src="https://img.shields.io/badge/build-from%20source-2ea44f?style=for-the-badge" alt="Build from source">
</p>

<p align="center">
  <img src="assets/freefall-readme-hero-light.png" alt="Freefall on a Mac: a spoken request, and the companion moving to the search field." width="720">
</p>

<p align="center">
  <a href="https://github.com/walidboulanouar/freefall">Original project</a>
  ·
  <a href="#what-it-does">English</a>
  ·
  <a href="#o-que-ele-faz">Português</a>
  ·
  <a href="#set-up-grok">Grok</a>
  ·
  <a href="#support">Support</a>
</p>

This repository is Matheus Carvalho's fork of [Freefall](https://github.com/walidboulanouar/freefall), the MIT-licensed open-source voice and screen agent for macOS ("talk, it clicks"). The fork adds **xAI Grok as a native provider**: planner, safety checker, and push-to-talk speech-to-text can all run on your `XAI_API_KEY`, with no OpenAI key.

Este repositório é o fork do Matheus Carvalho do [Freefall](https://github.com/walidboulanouar/freefall), o agente de voz e tela para macOS, de código aberto e licença MIT ("fale, ele clica"). O fork adiciona o **Grok da xAI como provedor nativo**: o planejador, o verificador de segurança e a transcrição do push-to-talk podem rodar só com a sua `XAI_API_KEY`, sem chave da OpenAI.

Build this fork from source. The upstream installers and update channel are unchanged and do not ship this Grok integration.

Compile este fork a partir do código. Os instaladores e o canal de atualização do projeto original não foram alterados e não incluem esta integração com o Grok.

## What it does

Freefall is a menu-bar app. You hold the talk shortcut (Control-Space by default), say what you want, and it plans against a live view of the screen. Commands stream out one line at a time (`click`, `type`, `press`, …). Each line passes the same safety gate before anything is injected.

With Grok selected:

- The planner is a vision model on the xAI Responses API (`https://api.x.ai/v1/responses`). The default is **`grok-4.7`**, which accepts text and images. `grok-4.6`, `grok-4.5`, `grok-4.3`, `grok-4.20-0309-reasoning`, and `grok-4.20-0309-non-reasoning` are selectable the same way.
- The safety checker asks Grok (`structured:xai:<model>`), not OpenAI.
- Push-to-talk uses xAI speech-to-text (`POST /v1/stt`, model `grok-voice-transcribe-2.0`). On-device speech (`whisper-local`, Parakeet, Canary, Whisper) still wins when you pick it.
- Dry-run stays the default on the command line. The app still defaults to Background. Drive mode stays off until you allow it. Esc twice still stops everything. Nothing here weakens those guardrails.

<p align="center">
  <img src="assets/freefall-hook-talk-small.gif" alt="You speak, and the Freefall companion flies to the right spot on screen." width="420">
</p>

## O que ele faz

O Freefall é um app na barra de menus. Você segura o atalho de fala (Control-Space por padrão), diz o que quer, e ele planeja em cima de uma visão ao vivo da tela. Os comandos saem uma linha por vez (`click`, `type`, `press`, …). Cada linha passa pelo mesmo portão de segurança antes de qualquer clique ou tecla.

Com o Grok selecionado:

- O planejador é um modelo com visão na API Responses da xAI (`https://api.x.ai/v1/responses`). O padrão é **`grok-4.7`**, que aceita texto e imagem. `grok-4.6`, `grok-4.5`, `grok-4.3`, `grok-4.20-0309-reasoning` e `grok-4.20-0309-non-reasoning` podem ser escolhidos do mesmo jeito.
- O verificador de segurança pergunta ao Grok (`structured:xai:<modelo>`), não à OpenAI.
- O push-to-talk usa a transcrição da xAI (`POST /v1/stt`, modelo `grok-voice-transcribe-2.0`). A fala no próprio Mac (`whisper-local`, Parakeet, Canary, Whisper) continua valendo quando você a escolhe.
- No terminal, o padrão continua sendo o dry-run (não injeta nada). No app, o padrão continua sendo Background. O modo Drive continua desligado até você permitir. Esc duas vezes continua parando tudo. Nada aqui afrouxa essas proteções.

## Architecture

```mermaid
flowchart LR
    S[Screen stream<br/>change-gated JPEG] --> P
    V[Push to talk] --> STT[Speech to text<br/>xAI STT or on-device]
    STT --> D{Safety and intent<br/>Grok when the planner is xAI}
    D --> P[Planner<br/>xAI Responses · grok-4.7]
    P -->|one command per line| G[Safety gate<br/>rules, risk, confirmation]
    D --> G
    G --> E[Executor on this Mac<br/>mouse and keyboard]
    E --> M[Your Mac]
    M -->|fresh frames| S
    U[You: Esc twice<br/>mouse or keyboard] -.->|stop or pause| E
```

The brain is Python (`src/freefall`). The macOS app is Swift (`app/`). Keys stay in the login Keychain and are passed only as environment variables of the brain process the app starts. There is no telemetry.

O cérebro é Python (`src/freefall`). O app de macOS é Swift (`app/`). As chaves ficam na Keychain de login e só entram como variáveis de ambiente do processo do cérebro que o app inicia. Não há telemetria.

## Install

macOS 14 or later, the Command Line Tools (`xcode-select --install`, Xcode itself is not required), and Python 3.11+ or [uv](https://docs.astral.sh/uv/).

**Build from source.** That is the supported way to run this fork, because the Grok provider lives in this tree and not in the upstream release channel.

```bash
git clone https://github.com/manansbdb/freefall && cd freefall
make app                      # Python brain in .venv + Freefall.app
open app/build/Freefall.app
```

Terminal only:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"       # add ,voice for the microphone
make doctor
```

The first open of an ad-hoc build is blocked by macOS until you allow it in System Settings > Privacy & Security (**Open Anyway**), or right-click the app and choose **Open**. Onboarding asks for Screen Recording, Accessibility, and Microphone, then runs a dry run: it plans on your real screen and clicks nothing.

## Instalação

macOS 14 ou mais novo, as Command Line Tools (`xcode-select --install`; o Xcode em si não é necessário) e Python 3.11+ ou [uv](https://docs.astral.sh/uv/).

**Compile a partir do código.** É o caminho certo para este fork: o provedor Grok está nesta árvore, e não no canal de release do projeto original.

```bash
git clone https://github.com/manansbdb/freefall && cd freefall
make app                      # cérebro Python em .venv + Freefall.app
open app/build/Freefall.app
```

Só o terminal:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"       # acrescente ,voice para o microfone
make doctor
```

O macOS bloqueia a primeira abertura de um build ad-hoc até você permitir em Ajustes do Sistema > Privacidade e Segurança (**Abrir Mesmo Assim**), ou clicar com o botão direito no app e escolher **Abrir**. A introdução pede Gravação de Tela, Acessibilidade e Microfone, e então faz um dry-run: planeja na sua tela de verdade e não clica em nada.

## Set up Grok

1. Create a key at [console.x.ai](https://console.x.ai). It is billed by xAI; this project does not proxy it and does not add a key of its own.
2. In the app: Settings > Models > **xAI**, paste the key. It is stored in the login Keychain under the account `XAI_API_KEY`, same pattern as the other providers. The default model is `grok-4.7`. Change the model field to any vision-capable id your key can call.
3. On the command line:

```bash
export XAI_API_KEY="..."      # never commit this
freefall doctor
freefall run --dry-run --text "open the Downloads folder" --provider xai:grok-4.7
```

You do not need `OPENAI_API_KEY`. When the provider is `xai:` or `grok:` and you did not set another checker or speech engine, the brain uses:

| Piece | Spec | Where it goes |
|---|---|---|
| Planner | `xai:grok-4.7` (or the model you set) | `POST https://api.x.ai/v1/responses` |
| Safety checker | `structured:xai:<same model>` | the same Responses API, JSON answers |
| Push-to-talk | `xai:grok-voice-transcribe-2.0` | `POST https://api.x.ai/v1/stt` |

Screenshots are sent as `input_image` data URLs (`detail: high`). Reasoning effort defaults to `low` so command lines fit the planner's token budget; Grok 4.7's own default is `high`. Override with `FREEFALL_XAI_REASONING=medium` (also `low`, `high`, `xhigh`). Model ids containing `non-reasoning` are not sent a reasoning field.

Keep voice on the Mac instead of xAI speech:

```bash
freefall run --dry-run --voice --provider xai:grok-4.7 --stt parakeet:v3
# or a Whisper server on 127.0.0.1 only:
freefall run --dry-run --voice --provider xai:grok-4.7 --stt whisper-local --stt-language pt-BR
```

An explicit `--decider local` (or any checker that is not the stock OpenAI one) is left as you set it. The offline checker is also what runs when `XAI_API_KEY` is missing: the brain does not quietly call OpenAI instead.

xAI's Responses API retains new responses for 30 days and then deletes them (their documentation, December 2026). Frames and transcripts you send are subject to that policy. There is still no telemetry from Freefall itself.

Other providers (OpenAI, Anthropic, Gemini, OpenRouter, DeepSeek, Ollama, a ChatGPT plan through the Codex CLI) work as in the original project. `grok:` is an alias of `xai:`.

## Configurar o Grok

1. Crie uma chave em [console.x.ai](https://console.x.ai). A cobrança é da xAI; este projeto não faz proxy e não embute chave nenhuma.
2. No app: Ajustes > Modelos > **xAI**, cole a chave. Ela fica na Keychain de login, na conta `XAI_API_KEY`, no mesmo padrão dos outros provedores. O modelo padrão é `grok-4.7`. Troque o campo do modelo por qualquer id com visão que a sua chave possa chamar.
3. No terminal:

```bash
export XAI_API_KEY="..."      # nunca faça commit disto
freefall doctor
freefall run --dry-run --text "open the Downloads folder" --provider xai:grok-4.7
```

Não é preciso `OPENAI_API_KEY`. Quando o provedor é `xai:` ou `grok:` e você não escolheu outro verificador ou outro motor de fala, o cérebro usa:

| Peça | Spec | Para onde vai |
|---|---|---|
| Planejador | `xai:grok-4.7` (ou o modelo que você definiu) | `POST https://api.x.ai/v1/responses` |
| Verificador de segurança | `structured:xai:<o mesmo modelo>` | a mesma API Responses, respostas em JSON |
| Push-to-talk | `xai:grok-voice-transcribe-2.0` | `POST https://api.x.ai/v1/stt` |

As capturas vão como data URL `input_image` (`detail: high`). O esforço de raciocínio padrão é `low`, para as linhas de comando caberem no orçamento de tokens do planejador; o padrão do Grok 4.7 é `high`. Troque com `FREEFALL_XAI_REASONING=medium` (também `low`, `high`, `xhigh`). Modelos cujo id contém `non-reasoning` não recebem campo de raciocínio.

Para a voz ficar no Mac, em vez da fala da xAI:

```bash
freefall run --dry-run --voice --provider xai:grok-4.7 --stt parakeet:v3
# ou um servidor Whisper só em 127.0.0.1:
freefall run --dry-run --voice --provider xai:grok-4.7 --stt whisper-local --stt-language pt-BR
```

Um `--decider local` explícito (ou qualquer verificador que não seja o padrão da OpenAI) permanece como você definiu. O verificador offline também é o que roda quando falta `XAI_API_KEY`: o cérebro não chama a OpenAI no lugar.

A API Responses da xAI guarda respostas novas por 30 dias e depois apaga (documentação deles, dezembro de 2026). Quadros e transcrições que você envia seguem essa política. O Freefall em si continua sem telemetria.

Os outros provedores (OpenAI, Anthropic, Gemini, OpenRouter, DeepSeek, Ollama, plano ChatGPT pelo Codex CLI) funcionam como no projeto original. `grok:` é um alias de `xai:`.

## Safety

These are the original guardrails. This fork does not turn any of them off.

- **Dry-run is the command-line default.** `freefall run` prints the commands and injects nothing until you pass `--live` and confirm.
- **Background is the app default.** It acts inside the target app while your pointer stays put. Drive mode uses the real mouse and keyboard and stays off until you allow it in Settings.
- **Confirmation before what you cannot undo.** Send, delete, pay, and credentials ask first. Deny rules still apply if you turn confirmations off.
- **Esc twice, within one second, stops everything** and releases held keys. Moving the mouse or typing pauses the agent in Drive and Dry-run.
- **Password fields are never read.**
- **No telemetry.** Timing logs stay on the machine under `runs/`.

<p align="center">
  <img src="assets/freefall-feature-modes.png" alt="Dry-run clicks nothing. Background keeps your pointer still. Drive moves the real mouse. Esc twice stops everything." width="720">
</p>

## Segurança

Estas são as proteções originais. Este fork não desliga nenhuma delas.

- **Dry-run é o padrão do terminal.** `freefall run` mostra os comandos e não injeta nada até você passar `--live` e confirmar.
- **Background é o padrão do app.** Ele age dentro do app alvo enquanto o seu ponteiro fica parado. O modo Drive usa o mouse e o teclado de verdade e fica desligado até você permitir nos Ajustes.
- **Confirmação antes do que não dá para desfazer.** Enviar, apagar, pagar e credenciais pedem confirmação. As regras de bloqueio continuam valendo se você desligar as confirmações.
- **Esc duas vezes, em até um segundo, para tudo** e solta as teclas seguradas. Mexer no mouse ou digitar pausa o agente em Drive e Dry-run.
- **Campos de senha nunca são lidos.**
- **Sem telemetria.** Os logs de tempo ficam na máquina, em `runs/`.

## Voice that stays on your Mac

`--stt whisper-local` (in the app: Settings > Voice > "Voice stays on this Mac") turns speech into text on a Whisper server bound to a literal loopback address (`127.0.0.1` or `::1`). Other hosts, redirects, and proxies are refused, and no key is sent. Live mode is refused while this is on, because Live streams the microphone to its model. The text of the request still goes to the planner you picked.

See the original project's notes if you want the whisper.cpp server command. Another port: `FREEFALL_WHISPER_LOCAL_BASE_URL=http://127.0.0.1:PORT/v1`. On-device models (`parakeet:v3`, `canary:180m-flash`, `whisper:small`, `whisper:turbo`) run inside the brain; `freefall speech-model install parakeet:v3`, then `--stt parakeet:v3`.

With an xAI planner, choosing any of these keeps the audio on the Mac. The safety checker still uses Grok, which sees the text of the request and, when a command is risky, the screen.

## Voz que fica no Mac

`--stt whisper-local` (no app: Ajustes > Voz > "Voice stays on this Mac") transforma fala em texto num servidor Whisper preso a um endereço de loopback literal (`127.0.0.1` ou `::1`). Outros hosts, redirecionamentos e proxies são recusados, e nenhuma chave é enviada. O modo Live fica recusado enquanto isso está ligado, porque o Live manda o microfone para o modelo. O texto do pedido ainda vai para o planejador que você escolheu.

Os comandos do servidor whisper.cpp estão nas notas do projeto original. Outra porta: `FREEFALL_WHISPER_LOCAL_BASE_URL=http://127.0.0.1:PORT/v1`. Os modelos no aparelho (`parakeet:v3`, `canary:180m-flash`, `whisper:small`, `whisper:turbo`) rodam dentro do cérebro; `freefall speech-model install parakeet:v3`, depois `--stt parakeet:v3`.

Com um planejador xAI, qualquer uma dessas opções deixa o áudio no Mac. O verificador de segurança continua usando o Grok, que vê o texto do pedido e, quando um comando é arriscado, a tela.

## What leaves this Mac

While Freefall runs, the screen (or one app's windows in Private mode), the text of the app you are using, and your voice while you hold the talk shortcut go to the providers you picked. The menu bar names them. With **xAI** selected and voice not forced on-device, that recipient is xAI for the planner, the safety check, and push-to-talk. A saved OpenAI key is not used and is not listed.

| Who | What | When |
|---|---|---|
| xAI (Grok) | Newest frame, task, accessibility text, app notes | Each planning turn, and each safety check |
| xAI speech-to-text | Push-to-talk audio | Each time you talk, unless you picked on-device speech |
| A local model or on-device speech | Stays on this Mac | When you pick them |

## O que sai deste Mac

Enquanto o Freefall roda, a tela (ou as janelas de um app no modo privado), o texto do app que você está usando e a sua voz enquanto você segura o atalho de fala vão para os provedores que você escolheu. A barra de menus diz os nomes. Com **xAI** selecionado e a voz não forçada para o aparelho, o destinatário é a xAI para o planejador, a checagem de segurança e o push-to-talk. Uma chave da OpenAI salva não é usada e não aparece na lista.

| Quem | O quê | Quando |
|---|---|---|
| xAI (Grok) | Quadro mais recente, tarefa, texto de acessibilidade, notas do app | Cada turno de planejamento e cada checagem de segurança |
| Transcrição da xAI | Áudio do push-to-talk | Cada vez que você fala, a menos que tenha escolhido fala no aparelho |
| Um modelo local ou fala no aparelho | Fica neste Mac | Quando você escolhe isso |

## Support

If this fork is useful, you can support Matheus Carvalho:

**BTC** `bc1q0qfnlnxyum9u45stzxe0a7jnhtj4j0usfkqdjw`

## Apoie

Se este fork for útil, você pode apoiar o Matheus Carvalho:

**BTC** `bc1q0qfnlnxyum9u45stzxe0a7jnhtj4j0usfkqdjw`

## Credits

Freefall was created by Walid Boulanouar and the [Freefall contributors](https://github.com/walidboulanouar/freefall). This fork, including the native xAI provider, is a modification by Matheus Carvalho. The original project remains the upstream: [https://github.com/walidboulanouar/freefall](https://github.com/walidboulanouar/freefall).

Thank you to everyone who designed the safety gate, the macOS app, and the provider adapters this Grok integration follows.

## Créditos

O Freefall foi criado por Walid Boulanouar e pelos [contribuidores do Freefall](https://github.com/walidboulanouar/freefall). Este fork, incluindo o provedor nativo da xAI, é uma modificação do Matheus Carvalho. O projeto original continua sendo o upstream: [https://github.com/walidboulanouar/freefall](https://github.com/walidboulanouar/freefall).

Obrigado a quem desenhou o portão de segurança, o app de macOS e os adaptadores de provedor que esta integração com o Grok segue.

## License

MIT. See [LICENSE](LICENSE). The original copyright notice is intact. Matheus Carvalho is listed for his modifications.

The optional pointer lane talks to [Dexter-1 0.8B](https://huggingface.co/SteelmanLabs/Dexter-1-0.8B) by Steelman Labs (Apache 2.0). It is not bundled.

## Licença

MIT. Veja [LICENSE](LICENSE). O aviso de copyright original permanece. Matheus Carvalho está listado pelas modificações dele.

A faixa opcional de ponteiro fala com o [Dexter-1 0.8B](https://huggingface.co/SteelmanLabs/Dexter-1-0.8B), da Steelman Labs (Apache 2.0). Ele não vem incluído.
