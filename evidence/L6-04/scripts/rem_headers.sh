R=${ROOTFS_X:?ROOTFS_X not set}
B=$R/oem/YoudaoDictPen/output/tts/Fontsyd/model/frontend
D=$R/oem/YoudaoDictPen/output/tts/Fontsyd/model
echo '== mecab dics first 96 bytes'
for f in $B/mecab-darts/sys.dic $B/mecab-darts/unk.dic $B/sys.dic $B/unk.dic; do echo "FILE ${f#$D/}"; od -A d -t x1 -N 96 "$f"; done
echo '== char.bin first 64'
for f in $B/char.bin $B/mecab-darts/char.bin; do echo "FILE ${f#$D/}"; od -A d -t x1 -N 64 "$f"; done
echo '== matrix.bin head 8'
for f in $B/matrix.bin $B/mecab-darts/matrix.bin; do echo "FILE ${f#$D/}"; od -A d -t u2 -N 8 "$f"; done
echo '== small text files'
for f in bert_prosody_eng.bin.uk eng_t2s.txt tokens.txt tokens_jsut.txt vocabulary.txt phone_ids.txt; do echo "FILE $f"; cat "$B/$f"; echo; done
echo '== line counts text'
wc -l $B/tn_rules.txt $B/rules.txt $B/rule $B/latex_rule.txt $B/idioms.txt $B/table.csv $B/U+11xx.txt $B/U+31xx.txt $B/en_ko.txt $B/eng_t2s.txt $B/tokens.txt $B/tokens_jsut.txt $B/vocabulary.txt $B/phone_ids.txt 2>&1
echo '== header hex custom binaries'
for f in char_word_dict.bin char_word_dict.bin.link engdict.dat england_engdict.dat england_engdict_nowfst.dat homographmodel.mnn.bin.uk homographmodel.mnn.bin.xcx.v4 front_zh_singlealbert_g2p_prosody.mnn.bin.deletejb.serialize.multi_prosody_pos.merge_dyz_table patch.txt.bin; do echo "FILE $f"; od -A d -t x1 -N 48 "$B/$f"; done
echo '== diff char_word_dict vs link'
cmp -l $B/char_word_dict.bin $B/char_word_dict.bin.link 2>/dev/null | wc -l
cmp $B/char_word_dict.bin $B/char_word_dict.bin.link 2>&1 | head -3
echo '== printable ratio mnn'
for f in homographmodel.mnn.bin.uk homographmodel.mnn.bin.xcx.v4 front_zh_singlealbert_g2p_prosody.mnn.bin.deletejb.serialize.multi_prosody_pos.merge_dyz_table; do echo -n "$f "; tr -d -c '\11\12\15\40-\176' < "$B/$f" | wc -c; done
echo '== strings MNN markers'
for f in homographmodel.mnn.bin.uk homographmodel.mnn.bin.xcx.v4 front_zh_singlealbert_g2p_prosody.mnn.bin.deletejb.serialize.multi_prosody_pos.merge_dyz_table char_word_dict.bin engdict.dat england_engdict_nowfst.dat; do echo "### $f"; strings -n 8 "$B/$f" | grep -aiE 'MNN|NCNN|onnx|tensorflow|bert|vocab|www|http|\.com' | sort -u | head -8; done
