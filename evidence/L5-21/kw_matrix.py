#!/usr/bin/env python3
"""L5-21: keyword matrix over atom_tables.json (exact atom hits per keyword, per module).
Usage: python3 kw_matrix.py <atom_tables.json> <out kw_matrix.txt>
"""
import sys, json, os
at = json.load(open(sys.argv[1], encoding='utf-8'))
KWS = ['getMathBookManager', 'mathbook', 'getVideoManager', 'getSoundPlayerManager', 'soundPlayer', 'getGlobalManager',
       'getLogManager', 'userCenterCommon', 'getUserCenterManager', '$service_proxy', 'jsapi', '$falcon', 'navTo',
       'falcon://', '$jump', '$log', '$toast', '$npage', '$page', 'setSupportBack', 'backpressed', 'requestData',
       'getTextbook', 'getKnowledgePoint', 'getLearningContent', 'knowledgePointStudyInfoRecord', 'getMathSeniorTextbook',
       'playFile', 'closePageById', 'judgeLogin', 'isLogin', '$dom', 'scrollToElement', 'launchMode',
       '$nextTick', 'onLoad', 'onShow', 'onHide', 'onUnload', 'onLaunch', 'onDestroy', 'pageShowing', 'pageHidden',
       'created', 'mounted', 'beforeDestroy', 'beforeVueInstantiate', 'setRootComponent', 'loadRootPage',
       'course_study_show', 'course_study_test_click', 'course_study_test_show', 'course_study_test_report_show',
       'course_study_video_click', 'course_study_test_report_again_click', 'course_study_test_report_details_click',
       'RequestNetwork', 'QuitConfirmDialog', 'ExercisesResult', 'OptionQue', 'Analysis', 'MathText', 'YDRichText',
       'SelectList', 'AllPointList', 'HorizontalScroller', 'VerticalScroller', 'BasePage', 'LoadingDataTips']
lines = []
for k in KWS:
    hit = sorted(f.replace('.js.bin', '') for f, v in at.items() if k in v['atoms'])
    lines.append('%s (%d): %s' % (k, len(hit), ', '.join(hit)))
open(sys.argv[2], 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('OK', len(KWS))
