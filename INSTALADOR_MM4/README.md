# Metal Max 4 — Instalador público PT-BR

O executável público é compilado com `build_bcci.ps1`. A interface está em `main_bcci.py` e `mm4_installer/bcci_gui.py`. A montagem usa `bcci_setup.py` e os módulos `mm4_bcci_patch.py` e `mm4_aplicar_bcci_ptbr.py`, em `WORKSPACES/CODEX_V5/scripts`. `azahar.py` contém o download oficial verificado e `windows.py`, o atalho nativo e a leitura local do ícone.

O mesmo executável oferece **Jogo base** e **Completa**. A edição Base usa só a ROM japonesa e gera um cartucho `.3ds`. `base_setup.py` lê apenas as operações do cartucho no BPS BCCI e aplica os ajustes BASE de `mm4_installer/assets/base.json`. O SHA-256 da saída corresponde ao BPS manual avulso. A edição Completa mantém o BCCI e suas camadas. Cada edição tem sua própria pasta de destino e atalho, e ambas oferecem instalação opcional do Azahar.

O executável e a janela usam `mm4_installer/assets/metal_max_4.ico`, extraído do ícone SMDH do cartucho japonês de referência. O arquivo ICO conserva as imagens originais de 24 e 48 pixels.

Para conferir a edição Base pelo executável, use `--diagnostico instalar --edicao base --modo bundle --rom CARTUCHO.3ds --saida PASTA_NOVA --relatorio VALIDACAO.json`. A edição Completa usa `--edicao completa` e recebe também `--update` e `--dlc`.

Para compilar no Windows x64, instale as versões de `requirements-build.txt` no ambiente de desenvolvimento e execute `./build_bcci.ps1` a partir de `INSTALADOR_MM4`. O build incorpora os dois arquivos aprovados de tradução e as licenças de `FINAL/03_PATCH_TRADUCAO`. O resultado é `dist/Instalador_MetalMax4_PTBR_BCCI.exe`. ROMs, Updates, DLCs e o emulador ficam fora do executável.

O modo BCCI funciona offline. O modo completo usa o pacote oficial portátil MXE, com versão, tamanho e SHA-256 conferidos. Para atualizar a versão do emulador, revise o tag, o SHA-256 do pacote e do executável e o caminho relativo, depois valide o boot e as camadas com a nova versão.

## Instalador anterior

Instalador Windows x64 da tradução pura V109_R32. Código próprio sob GPL-3.0-only. Kernell Tozi – 2026.

## Uso

Coloque `MetalMax4_PTBR_Patch.zip` e `DLC_Descritores_PTBR.zip` ao lado do executável. Selecione a ROM japonesa, o Update 1.1 original e a pasta de dados do Azahar com a DLC já instalada. A validação ocorre em segundo plano. O instalador confere o Title ID, a versão, os SHA-256 do TMD de conteúdo e os SHA-256 dos 67 descritores.

`dlc.py` lê os arquivos em claro já instalados, identifica os descritores pelos bytes e confere se cada caminho RomFS é único no título. Aceita os inventários de 532 e 711 conteúdos quando os hashes esperados correspondem. Um arquivo opaco, ausente ou divergente interrompe a operação antes de gravar. Os IPS são instalados em `load/mods/0004008C000AFD00/romfs_ext`. Remoção e reaplicação usam um registro dos arquivos gerenciados, preservando mods de terceiros. O instalador trabalha com a instalação existente do usuário e deixa a instalação de CIAs a cargo do emulador.

**Traduzir só a DLC** e **Remover tradução da DLC** operam no perfil selecionado. **Aplicar tradução** processa também o cartucho e o Update 1.1. O programa valida os resultados antes de entregar a pasta `Metal Max 4 PT-BR`. Veja `LEIA-ME_INSTALADOR.md` para os requisitos de execução.

## BCCI e Azahar

O BCCI contém o cartucho traduzido. O Update 1.1 é entregue como arquivos separados e a DLC continua no perfil do Azahar, com os IPS em LayeredFS. `bundle.py` relê e confere o SHA-256 do cartucho empacotado. [Formato BCCI do Azahar](https://github.com/azahar-emu/azahar/pull/2369)

`azahar.py` baixa a versão de referência 2127.1.1 ou a estável mais recente pelo GitHub oficial. Verifica o tamanho do pacote, o SHA-256 quando informado e os caminhos extraídos. O download cria uma instalação portátil independente. Para usar a DLC existente, execute o jogo no perfil selecionado. [Projeto independente Azahar](https://github.com/azahar-emu/azahar)

## Compilar

Use Windows x64 e Python 3.13 com Tcl/Tk. O executável contém o runtime necessário.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\build.ps1 -Python .\.venv\Scripts\python.exe
```

O resultado fica em `dist\Instalador_MetalMax4_PTBR.exe`. A máscara do mascote em preto e branco e o ICO acompanham o código. Se for preciso regenerar o ícone, execute `gerar_icone.py` com Pillow. A compilação usa o ICO pronto e dispensa Pillow.

Para conferir o posicionamento do rodapé no executável, execute o diagnóstico `--diagnostico interface --dpi 100 --relatorio CAMINHO` e repita com 125 e 150. O teste registra dimensões iniciais, mínimas e necessidade de rolagem.

Os diagnósticos `dlc-validar`, `dlc-aplicar`, `dlc-remover` e `dlc-logs` aceitam `--dlc PASTA` e `--relatorio ARQUIVO`. Use `--pacote CAMINHO_DO_ZIP` ao executar o fonte fora da pasta de distribuição. `dlc-logs` lista os descritores que o Azahar registrou como efetivamente carregados com IPS.

Consulte [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) para as licenças e autorias.

