# Bloodstained: Curse of the Moon em português do Brasil

Tradução de fã, grátis, para a versão da Steam (1.1.2). O jogo só vem em inglês e japonês; aqui o português entra no lugar do inglês.

![Tela de opções em português](imagens/opcoes.png)

## Baixar e instalar

Pegue o arquivo do seu sistema em [Versões](../../releases/latest) e feche o jogo antes de instalar.

- **Windows:** extraia o `.zip`, abra `bloodstained-cotm-ptbr-windows.exe` e clique em **Instalar tradução**. O Windows pode mostrar um aviso, porque o programa não tem assinatura paga; confira se baixou daqui e use "Mais informações" > "Executar assim mesmo".
- **Linux e Steam Deck:** extraia o `.tar.gz` e abra `bloodstained-cotm-ptbr-linux`. Pelo terminal: `./bloodstained-cotm-ptbr-linux --instalar`.

O instalador acha o jogo sozinho nas pastas da Steam. Se não achar, escolha a pasta `Bloodstained Curse of the Moon`.

Para voltar ao original, abra o instalador de novo e escolha **Remover tradução**.

## O que foi traduzido

Menus, história, conversas, dicas, nomes de fase, Artes da Alma, imagens com texto (GAME OVER, por exemplo) e os cargos dos créditos. O logo continua como no original.

## O que foi testado

- Instalar, atualizar e remover, no Linux e, pelo Wine, no programa de Windows.
- No jogo: título, menus, opções, ficha do save e escolha de modo.
- Ainda não testados: Windows de verdade, Steam Deck e versões de outras lojas.

Achou um erro? Abra um aviso em [Issues](../../issues) com uma foto da tela.

## Nenhum arquivo do jogo está aqui

O instalador leva só as diferenças da tradução e monta o resultado com os arquivos da sua cópia. Sem o jogo original, ele não funciona. O executável do jogo e a proteção da Steam não são tocados.

## Para quem traduz jogos

- `ferramentas/motores/inti.py` lê e grava os arquivos da pasta `Data` (textos TTB e sprites OSB).
- `ferramentas/cotm.py` extrai, confere e monta. Boa parte do texto deste jogo é feita de sprites, com um retângulo por letra.
- `ferramentas/cotm_imagens.py` refaz as imagens com texto.
- `ferramentas/instalador/` gera os instaladores.

Para montar, copie a pasta `Data` da sua instalação para `jogos/bloodstained-cotm/original/Data` e rode (Python 3 com numpy e Pillow; para o instalador, também gcc e [llvm-mingw](https://github.com/mstorsjo/llvm-mingw) em `~/.local/opt`):

```
python3 ferramentas/cotm.py exportar
python3 ferramentas/cotm.py montar
python3 ferramentas/instalador/gerar.py jogos/bloodstained-cotm 1.2
```

As frases em português estão em `jogos/bloodstained-cotm/textos/traducao_pt.json`.

## Créditos

- Tradução e ferramentas: [TechComTudo](https://techcomtudo.com.br), com apoio de inteligência artificial.
- Documentação da cifra dos arquivos: xttl.

Pode usar de graça. Não venda e, se compartilhar, aponte para esta página.

Projeto de fã, sem vínculo com a INTI CREATES nem com a ArtPlay. Bloodstained: Curse of the Moon pertence aos seus donos. Compre o jogo na [Steam](https://store.steampowered.com/app/838310/).
