# Aplicação manual do patch do jogo base

O BPS traduz o cartucho japonês de Metal Max 4: Gekko no Diva. Ele inclui a correção de espera das mensagens em baús, itens e subidas de nível. Você só precisa do seu cartucho japonês compatível.

1. Baixe [MetalMax4_PTBR_BASE.bps](https://github.com/KernellTozi/metal-max-4-pt-br/releases/latest/download/MetalMax4_PTBR_BASE.bps).
2. Abra um aplicador que aceite BPS. No Windows, você pode usar a opção **Apply Patch** do Floating IPS.
3. Selecione o BPS e o dump japonês original em formato `.3ds` ou `.cci`.
4. Escolha um nome novo para salvar a saída. Use, por exemplo, `Metal Max 4 PT-BR.3ds`.
5. Compare o SHA-256 do arquivo gerado com a tabela abaixo.
6. Abra o jogo no Azahar em um perfil sem Update, DLC ou camadas de tradução de uma instalação anterior do Metal Max 4.

| Arquivo | Tamanho em bytes | SHA-256 |
| --- | ---: | --- |
| Cartucho japonês | 1073741824 | `c815bff9d8a41bde58bd98a08c698ea0d7a573c06a59c0d8af1144b8ad5b697f` |
| Patch BPS | 262337312 | `7a9e3745e29e7b43c73e40921dca62a08ff4ccd238240a99f027cba1403b0f61` |
| Cartucho traduzido | 1073741824 | `0858dc448c2a71968a1903a05b53f0a59664eacebc9b1855dbb84735683f395c` |

No PowerShell, use `Get-FileHash -Algorithm SHA256 -LiteralPath '.\Metal Max 4 PT-BR.3ds'`. Para conferir a entrada ou o patch, troque o caminho pelo nome do arquivo correspondente.

Se o aplicador acusar diferença no arquivo de origem, confira primeiro o hash do seu dump. Cartuchos recortados ou alterados têm hashes diferentes.

O [guia da edição Completa](INSTALACAO.md) também explica como montar o BCCI com a atualização e a DLC pelo código-fonte do projeto.
