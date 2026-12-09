cd "../校准"
for c in 1 2 4; do for L in 1 2 4 8 15; do t=B_L${L}_c${c}_s0; [ -f work/${t}_region.pkl ] || echo $t; done; done | xargs -P 2 -I{} sh -c 'python3 m_region.py {} > work/{}_region.log 2>&1'
for c in 1 2 4; do for L in 1 2 4 8 15; do t=B_L${L}_c${c}_s0; S=30; [ $L -ge 8 ] && S=40; [ -f ../校准/work/${t}_flow.json ] || echo "$t $S"; done; done | xargs -P 2 -L1 sh -c 'python3 "../第二个身体/flow.py" $0 bench/$0.png $1 $1 60.48859934853421 > work/$0_flow.log 2>&1'
echo ALLDONE
