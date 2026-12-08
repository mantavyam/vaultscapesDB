#!/bin/zsh
cd "${0:A:h}"
lane() { for spec in "$@"; do s=${spec%%:*}; n=${spec#*:}; ./one.sh $s $n moves/$n.json 60; done }
lane CSE702-AI:CSE702-M1-Problem-Solving-and-Scope-of-AI IT702-CC:IT702-M1-Introduction IT702-CC:IT702-M2-Cloud-Architecture IT702-CC:IT702-M5-Market-Based-Management-of-Clouds CSE704-DA:CSE704-M3-Association-and-Recommendation-System &
lane IT702-CC:IT702-M3-Virtualization IT702-CC:IT702-M4-Cloud-Security CSE704-DA:CSE704-M1-Introduction-to-Big-Data CSE704-DA:CSE704-M2-Clustering-and-Classification &
lane CSE704-DA:CSE704-M4-NoSQL-Data-Management-and-Visualization CSE702-AI:CSE702-M2-Knowledge-Representation CSE702-AI:CSE702-M3-Understanding-Natural-Languages CSE702-AI:CSE702-M4-Expert-Systems-and-Machine-Learning CSE702-AI:CSE702-M5-Introduction-to-Robotics &
wait
echo DEEP DONE
