#!/bin/sh
ROOT=/home/ydpen/ydpen/data/rootfs_x
ls -la $ROOT/oem/YoudaoDictPen/output | head -40
echo '--libs--'; ls $ROOT/oem/YoudaoDictPen/output/libs | head -40; echo count=$(ls $ROOT/oem/YoudaoDictPen/output/libs | wc -l)
echo '--usrlib--'; ls $ROOT/usr/lib | head -40; echo count=$(ls $ROOT/usr/lib | wc -l)
echo '--bin--'; ls $ROOT/usr/bin | head -40; echo count=$(ls $ROOT/usr/bin | wc -l)
echo DONE