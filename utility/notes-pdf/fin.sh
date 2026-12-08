#!/bin/zsh
cd "${0:A:h}"
lane() { for spec in "$@"; do s=${spec%%:*}; n=${spec#*:}; ./one.sh $s $n moves/$n.json 60; done }
lane IT702-CC:IT702-M1-Introduction IT702-CC:IT702-M2-Cloud-Architecture &
lane CSE702-AI:CSE702-M3-Understanding-Natural-Languages CSE704-DA:CSE704-M4-NoSQL-Data-Management-and-Visualization CSE702-AI:CSE702-M5-Introduction-to-Robotics &
wait; echo FIN DONE
