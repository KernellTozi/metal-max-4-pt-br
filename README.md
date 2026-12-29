# Metal Max 4 — Tradução PT-BR

Tradução independente de **Metal Max 4: Gekko no Diva** para português brasileiro, feita diretamente do japonês. Inclui diálogos, menus, descrições de itens e técnicas, gráficos de interface e cenas legendadas.

## Download

**[Baixar a versão mais recente](https://github.com/KernellTozi/metal-max-4-pt-br/releases/latest)**

Para jogar no Windows, baixe o [instalador `Instalador_MetalMax4_PTBR_BCCI.exe`](https://github.com/KernellTozi/metal-max-4-pt-br/releases/latest/download/Instalador_MetalMax4_PTBR_BCCI.exe). O mesmo programa atende às duas edições. **Você precisa da sua própria cópia japonesa do jogo.**

| Edição | O que você precisa | O que o instalador gera |
| --- | --- | --- |
| **Jogo base** | Cartucho japonês em `.3ds` ou `.cci`. Dá para jogar sem Update e sem DLC. | Cartucho traduzido em `.3ds` |
| **Completa** | Cartucho japonês, CIA do Update 1.1 japonês e CIA da DLC Archive de 532 conteúdos | BCCI e as camadas de tradução do Update e da DLC |

Prefere aplicar por conta própria? Baixe o [patch BPS do jogo base](https://github.com/KernellTozi/metal-max-4-pt-br/releases/latest/download/MetalMax4_PTBR_BASE.bps) e siga o [guia de aplicação manual](docs/PATCH_MANUAL.md).

## Imagens

![Tela de título da tradução](imagens/01_titulo.png)

![Tela de status e equipamento em português](imagens/02_status_equipamento.png)

![Loja de tanques em português](imagens/03_loja_de_tanques.png)

![Interface de batalha em português](imagens/04_batalha.png)

![Cena com legendas em português](imagens/05_cutscenes_legendadas.png)

## Instalação

1. Abra o instalador no Windows de 64 bits e selecione **Nova instalação**.
2. Escolha **Jogo base** ou **Completa**, indique a pasta de destino e selecione os arquivos japoneses solicitados. O instalador confere se eles são compatíveis.
3. Escolha se deseja gerar somente o jogo traduzido ou instalar também o Azahar portátil com um atalho na área de trabalho. A geração do jogo funciona offline. O download opcional do Azahar precisa de internet.

### Atualizar de uma versão anterior

Salve dentro do jogo e feche o Azahar. No instalador novo, escolha a edição que você já usa, clique em **Atualizar ou retomar** e selecione a pasta da instalação existente. Ao voltar a jogar, carregue o save pelo menu do jogo, pois save states podem ser incompatíveis entre versões. [Guia de instalação e atualização](docs/INSTALACAO.md)

## Os arquivos certos

| Componente | Como conferir |
| --- | --- |
| **Cartucho japonês** | `1.073.741.824` bytes, SHA-256 `c815bff9d8a41bde58bd98a08c698ea0d7a573c06a59c0d8af1144b8ad5b697f` |
| **Update** | CIA japonês da versão 1.1. O instalador verifica o SHA-256. |
| **DLC** | CIA da edição Archive de 532 conteúdos, `41.312.960` bytes, CRC32 `4CC46852`. O instalador verifica o SHA-256. |

## Aplicação manual

- **Jogo base.** Use um aplicador BPS, como o Floating IPS, e selecione o cartucho japonês original como entrada. O [guia do BPS](docs/PATCH_MANUAL.md) traz as instruções e os hashes.
- **Completa.** O [guia de instalação](docs/INSTALACAO.md#montar-manualmente-a-edição-completa) explica como montar o BCCI e preparar as camadas com os arquivos japoneses.

## Bom saber

- O BCCI exige Azahar 2127.0 ou superior. A edição Completa foi verificada no Azahar 2127.0.1 para Windows x64. Ao transferir a instalação, leve o BCCI e as camadas de tradução juntos.
- Para jogar a edição Base, use um perfil do emulador sem Update, DLC ou camadas de tradução de outra instalação de Metal Max 4.
- A tradução pública preserva a jogabilidade original. O projeto distribui a tradução como patch para os arquivos que você já possui.

Encontrou um erro? [Abra uma issue](https://github.com/KernellTozi/metal-max-4-pt-br/issues) com a edição que você usa e, se possível, uma captura de tela.

## Código aberto

O código do [instalador](INSTALADOR_MM4/) usa a licença [GPL-3.0-only](LICENSE). [Como compilar](COMPILAR.md) · [SHA-256 dos downloads](SHA256SUMS.txt) · [Licenças de terceiros](INSTALADOR_MM4/THIRD_PARTY_NOTICES.md)

## Créditos

- **Kernell Tozi** — coordenação, revisão e testes de campanha.
- **Claude e Codex** — assistência na tradução e integração.
- **Héctor Gatti e Omnibus-Type** — tipografia Saira.
- **Equipe Azahar** — desenvolvimento e manutenção do [emulador Azahar](https://azahar-emu.org/).
