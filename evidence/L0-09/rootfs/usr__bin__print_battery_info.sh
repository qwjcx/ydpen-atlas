#!/bin/sh
delay=$1

if [ "" == "$delay" ]; then
	delay=60
fi

echo “record battery info every $delay sec”

cd /sys/class/power_supply/battery/
while true;do
	temp=`cat /sys/class/thermal/thermal_zone1/temp`
	info="`date`|`date +"%s"`|capacity|`cat capacity`|voltage|`cat voltage_now`|Current|`cat current_now`| $temp"
	echo $info
	echo $info >> /userdata/battery_info.log
	sleep $delay
done
