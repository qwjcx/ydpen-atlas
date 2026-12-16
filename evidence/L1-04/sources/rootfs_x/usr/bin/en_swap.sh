	# enable swap
	SWAP_PARTITION=/userdisk/swap/
	if [ ! -d $SWAP_PARTITION ];then
		mkdir -p $SWAP_PARTITION
	fi
	if [ ! -f "$SWAP_PARTITION/swap.file" ];then
		echo "create swap file"
		dd if=/dev/zero of=$SWAP_PARTITION/swap.file bs=1024 count=524288
	fi
	swap_file_size=`du -m $SWAP_PARTITION/swap.file | awk '{print $1}' | tr -cd "[0-9]"`;
	if [ $swap_file_size -lt 500 ];then
		rm $SWAP_PARTITION/swap.file
		echo "create swap file"
		dd if=/dev/zero of=$SWAP_PARTITION/swap.file bs=1024 count=524288
	fi
	mkswap $SWAP_PARTITION/swap.file
	swap_state=`swapon $SWAP_PARTITION/swap.file`
	if [ "" != $swap_state ];then
		rm $SWAP_PARTITION/swap.file
		echo "create swap file"
		dd if=/dev/zero of=$SWAP_PARTITION/swap.file bs=1024 count=524288
		mkswap $SWAP_PARTITION/swap.file
		swap_state=`swapon $SWAP_PARTITION/swap.file`
	fi
	echo 60 > /proc/sys/vm/swappiness

