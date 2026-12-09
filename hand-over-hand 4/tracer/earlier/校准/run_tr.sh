cd "../校准"
for c in 1 2 4; do for L in 1 2 4 8 15; do echo B_L${L}_c${c}_s0; done; done | xargs -P 2 -I{} sh -c 'python3 m_colour.py {} > work/{}_colour.log 2>&1; python3 m_stri2.py {} > work/{}_stri2.log 2>&1'
echo ALLDONE
