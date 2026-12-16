#echo powersave > /sys/devices/platform/dmc/devfreq/dmc/governor
#echo powersave > /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor

echo N > /sys/module/printk/parameters/console_suspend
echo 1 > /sys/power/pm_print_times

while true;do
	cd /sys/class/power_supply/battery/
	info="`date`|`date +"%s"`|capacity|`cat capacity`|voltage|`cat voltage_now`|Current|`cat current_now`"
	echo $info >> /userdata/battery_info.log

	echo +1800 > /sys/class/rtc/rtc0/wakealarm
	/usr/bin/system_sleep_wakeup suspend
	/usr/bin/screen_onoff on
	sleep 60
	date >> /userdata/suspend_info.log
	cat /sys/kernel/debug/suspend_stats >> /userdata/suspend_info.log
done
