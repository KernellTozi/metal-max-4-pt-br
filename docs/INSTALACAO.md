# Metal Max 4 — Instalador público PT-BR

## Escolher a edição na v1.1.0

- **Jogo base** pede somente o cartucho japonês `.3ds` ou `.cci`. A saída é um cartucho traduzido `.3ds`.
- **Completa** pede também o Update 1.1 e a DLC japonesa Archive de 532 conteúdos. A saída é um BCCI com as camadas de tradução.

Nas duas edições você pode gerar apenas o jogo ou instalar também o Azahar oficial em um perfil portátil. Selecione **Atualizar ou retomar** e indique a pasta já instalada para continuar a instalação da mesma edição. Para a edição Base, mantenha o perfil do emulador sem o Update e a DLC do Metal Max 4.

Para o [patch manual do jogo base](PATCH_MANUAL.md), basta a ROM japonesa e um aplicador BPS.

### Montar manualmente a edição Completa

Baixe [MetalMax4_BCCI_R32.bps](https://github.com/KernellTozi/metal-max-4-pt-br/releases/download/v1.0.0/MetalMax4_BCCI_R32.bps) e [MetalMax4_BCCI_R32_Camadas_v1.0.1.zip](https://github.com/KernellTozi/metal-max-4-pt-br/releases/download/v1.0.1/MetalMax4_BCCI_R32_Camadas_v1.0.1.zip). Extraia o ZIP e ponha o BPS junto ao script. Com Python 3 instalado, execute no terminal dentro da pasta extraída:

```powershell
python .\mm4_aplicar_bcci_ptbr.py aplicar --rom "cartucho-japones.3ds" --update "update-japones.cia" --dlc "dlc-archive-japonesa.cia" --saida "Metal Max 4 PT-BR Completo"
```

Indique os caminhos dos seus três arquivos originais. Abra o BCCI gerado no Azahar 2127.0 ou superior e use as camadas exportadas da pasta `user` nesse perfil.

## Atualizar da v1.0 para a v1.0.1

Feche o Azahar e abra o instalador atual. Escolha **Completa**, clique em **Atualizar ou retomar** e selecione a pasta que já contém `Metal Max 4 PT-BR.bcci`. A correção atualiza a camada do Update 1.1 nos perfis gerenciados pelo instalador e reaproveita o BCCI e os saves.

Se você transferiu a instalação para outro dispositivo, exporte as novas camadas ou atualize a pasta de exportação. Leve a camada corrigida do Update ao perfil de destino.

## Requisitos da edição Completa

Selecione o cartucho japonês (`.3ds` ou `.cci`), o CIA da atualização japonesa 1.1 e o CIA da DLC Archive de 532 conteúdos (41.312.960 bytes, CRC32 `4CC46852`). O instalador confere cada original por SHA-256. Reserve espaço para a extração temporária do executável e pelo menos 1,6 GB no destino.

| Modo | Resultado |
| --- | --- |
| **Instalação completa para Windows** | Gera o jogo, baixa e verifica o Azahar 2127.0.1 MXE do repositório oficial, prepara um perfil portátil e cria **Metal Max 4 - PT-BR** na área de trabalho. Se a rede falhar, reabra o instalador, selecione a pasta da instalação existente e use **Atualizar ou retomar**. |
| **Gerar apenas o jogo traduzido (.bcci)** | Gera `Metal Max 4 PT-BR.bcci`, a pasta `user` com as camadas de tradução e um guia de instalação. Funciona offline e sem Azahar instalado. Para transferir o jogo, leve o BCCI e as camadas do Update e da DLC. |

O BCCI contém o cartucho traduzido e os dois CIAs japoneses intactos. O Azahar usa as camadas da pasta de dados para traduzir o Update e a DLC. No Windows, com um Azahar portátil colocado ao lado da pasta `user` exportada, abra manualmente o BCCI pelo menu **Arquivo**. Em um perfil existente ou em outra plataforma, consulte o guia gerado para localizar o diretório `load/mods`. O suporte a BCCI começa no Azahar 2127.0. A comprovação desta entrega foi feita no Azahar 2127.0.1 para Windows x64.

No modo completo, mantenha a pasta de instalação no mesmo local para preservar o atalho e os saves, gravados em `user` ao lado do executável portátil dentro de `Azahar`. Os arquivos do emulador são obtidos por HTTPS apenas quando solicitados. Use Windows 10 ou 11 x64 e drivers gráficos compatíveis com o Azahar.

O código em `INSTALADOR_MM4` é GPL-3.0-only. A pasta `licencas` acompanha a saída. O executável usa o ícone original do Metal Max 4 no Nintendo 3DS. O atalho usa o ícone extraído do cartucho escolhido, ou o mesmo ícone original quando a extração falhar.
