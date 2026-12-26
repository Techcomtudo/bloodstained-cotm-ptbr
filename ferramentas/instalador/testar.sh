#!/bin/bash
# testar.sh <pasta do jogo no estudio> <pasta temporaria> linux|windows  - testa em copias, nunca no jogo de verdade
J=$(realpath $1); T=$2/$3; mkdir -p "$T"; O=$J/original/Data; N=$J/build/instalador/esperado; B=$J/pacote
G="$T/Jogo d'ação ção"; if [ $3 = linux ]; then I() { "$B"/*-linux "$@"; }; else
 export WINEPREFIX=$2/prefixo WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=;winemenubuilder.exe="; I() { local a=$1; shift; if [ $# = 0 ]; then wine "$B"/*-windows.exe $a; else wine "$B"/*-windows.exe $a "Z:${1//\//\\}"; fi; }; fi
novo() { chmod -R u+w "$G" 2>/dev/null; rm -rf "$G"; mkdir -p "$G/Data"; cp $O/* "$G/Data/"; chmod -R u+w "$G"; }
eh() { local r=0; for f in $N/*; do n=$(basename $f); cmp -s $1/$n "$G/Data/$n" || r=1; done; return $r; }
resto() { for f in $O/*; do n=$(basename $f); [ -e $N/$n ] || cmp -s $f "$G/Data/$n" || return 1; done; }
ok() { if [ $? = 0 ]; then echo "ok    $1"; else echo "FALHA $1"; fi; }
ko() { if [ $? != 0 ]; then echo "ok    $1"; else echo "FALHA $1"; fi; }
A=$(ls $N | head -1); Z=$(ls $N | tail -1); M=traducao-ptbr-originais
novo; I --instalar "$G" >/dev/null; ok "instala"; eh $N; ok "arquivos iguais ao esperado"; resto; ok "resto do jogo intacto"
I --instalar "$G" >/dev/null; ok "instalar de novo nao estraga"; eh $N; ok "continua igual"
I --remover "$G" >/dev/null; ok "remove"; eh $O; ok "volta identico ao original"; [ ! -e "$G/$M" ]; ok "nao deixa sobra"
I --remover "$G" >/dev/null; ok "remover sem traducao"; eh $O; ok "nada muda"
printf x >> "$G/Data/$Z"; cp -r "$G" "$T/x"; I --instalar "$G" >/dev/null; ko "recusa jogo modificado"; diff -r "$G" "$T/x" >/dev/null; ok "sem tocar em nada"; rm -rf "$T/x"
novo; I --instalar "$G" >/dev/null; cp $O/$Z "$G/Data/$Z"; I --instalar "$G" >/dev/null; ok "completa instalacao parcial"; eh $N; ok "tudo traduzido"
printf y > "$G/Data/$A"; sed -i "s/^$A .*/$A $(printf y | sha256sum | cut -c1-64)/" "$G/$M/instalado.txt"; I --instalar "$G" >/dev/null; ok "atualiza versao antiga da traducao"; eh $N; ok "versao nova no lugar"
printf z > "$G/Data/$A"; I --remover "$G" >/dev/null; [ "$(cat "$G/Data/$A")" = z ]; ok "nao mexe em arquivo que a Steam atualizou"
I --instalar "$T" >/dev/null; ko "recusa pasta errada"
novo; cp $J/build/Data/* "$G/Data/"; I --instalar "$G" >/dev/null; ok "reconhece copia manual antiga"
novo; chmod a-w "$G"; I --instalar "$G" >/dev/null; r=$?; chmod u+w "$G"; (exit $r); ko "avisa sem permissao"; eh $O; ok "jogo intacto"
if [ $3 = linux ]; then novo; chmod a-w "$G/Data"; I --instalar "$G" >/dev/null; r=$?; chmod u+w "$G/Data"; (exit $r); ko "avisa se Data for protegida"; eh $O; ok "jogo intacto"; fi
novo; rm -rf "$G"
