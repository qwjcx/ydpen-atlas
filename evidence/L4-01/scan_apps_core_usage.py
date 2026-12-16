#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Server-side read-only lexical scan: preset .amr packages -> js.bin identifier tokens.
# NOT runtime verification: a hit means the identifier appears in the app's compiled JS bytecode.
import os, re, zipfile, sys, json
from collections import defaultdict, Counter
ROOT = '/home/ydpen/ydpen/data/rootfs_x'
DIRS = ['etc/miniapp/resources/presetpkgs', 'oem/secondary/etc/miniapp/resources/presetpkgs']
# js-callable method names unique to this class across the 16 core classes (length >= 8)
METHODS = {
'JSBlueToothProxy': 'bleClose bleDisconnect bleWrite btGetBattery btGetColor btGetInfo btStatus checkDoing isBleOpen isBtOpen isConnectBle scanStart scanStop'.split(),
'JSBrightnessProxy': 'getTpUpdateStatus'.split(),
'JSButtonEventModuleProxy': 'emitBottomSwipeBackEvent isHeadButtonPressed setButtonEventReady softButtonEvent'.split(),
'JSGlobalProxy': 'addUseOcrAppId asyncGetWordSpellVisible broadcastTopPanelShowingStatus captureAndSaveToPath clearTextEditContent closeIMApp closeTextEdit createDirectory createFile currentAppId currentPageName deleteUseOcrAppId disableCapAndOcr enableFalconStackManager enbaleService execShell feedBackTranslator feedBackVoiceAssistant fileExists getApolloDesktopStartupComplete getBagMode getBatteryInfoVisible getCharType getCloseScreenTime getCurrentAssistantStep getDirectorySize getEnvValue getHallDownState getIsSetShaked getLastAppId getLiftScanConfig getPlatform getPreviousAppId getRealMultiScan getTopPanelShowing getUseLLMStatus getUseOcrAppIds getWordSpellVisible httpGetOvermindConfig isAsrLocalEnabled isHaveChinese isLowMemoryPlatform isOnline isRestartScan isSupportPin isSurpportCamera isSurpportSecondaryStartup isSurpportVideo isThirdParty isUsingTestMode notifyHeadCameraViewStatus powerOff refreshHomePage removeStartupScanFile requestLteCardDetails requestLteRealNameStatus requestLteRealNameUrlCode requestWorkaround resetFactory resetVerify restartMiniapp sendApolloTextEditClosedSignal sendCallAppPageShowing sendDesktopStartupComplete sendExitAppSignal sendHomeStartSignal sendImPanelVisbileChangedSignal sendLangChangedSignal sendSentencesFollowFinishedSignal sendTextEditFinishedSignal sendTextMemoryFinishedSignal sendWifiConnectedOperateResult sendWordsFollowFinishedSignal setAloneScanMode setBagMode setCloseScreenTime setCurrentAppId setCurrentAssistantStep setCurrentVerifyState setHomeAppInitFinished setHomeModeIconShow setIsOpenScan setIsRightHandMode setLiftScanConfig setMiniappCreateFinishFlag setNavToAppId setShaked setShowImgScanMode setTopPanelShowing setUseLLM showSystemDialog showToast showTrafficDialog startAlmondMultiScan startEggVerifyTriggered startPermanentScreenOn startScan startSentencesFollow startTextEdit startTextMemory startWordSpell startWordsFollow stopPermanentScreenOn stopVideoPlayer textMemoryComplete themeName trafficDialogClicked translate unloginPageBackButtonTriggered verifyLicense'.split(),
'JSGsensornessProxy': 'businessStartTest reportDisable reportEnable reportGetAngle setCurrentPage setShakeStatus startTest stopTest wakeupDisable wakeupEnable'.split(),
'JSHeadCameraProxy': 'controlCameraPreview getOIDHeight getOIDWidth releaseImageDataBuffer setImageDataBuffer startCaptureHeadCamera stopCaptureHeadCamera'.split(),
'JSHttpBridgeProxy': 'httpBridge'.split(),
'JSLogManagerProxy': 'addClock addClockToPrint clearReport getCurAppIdPageName printReport uploadStartupLog writeErrorLog writeToFile'.split(),
'JSLteProxy': 'entryAirplaneMode exitAirplaneMode getIccid getLteImei getLteProvider getLteQual getRevision getStatus startLteQualTimer stopLteQualTimer'.split(),
'JSSoundPlayerProxy': 'playBase64 playFile playMediaSection playOnlineAudio playOnlineAudioByMoreTransApp playStreamTts quickStop setPlayTTSParam switchTtsAutoPronType'.split(),
'JSStrUtilsProxy': 'createUuid guessTextLanguage trimPunctuation'.split(),
'JSTelProxy': 'answerFirstCall answerSecondCall enterSimpin getCallingWaitOpen getDataFlow getForwardAlwaysInfo getForwardInBusyInfo getForwardNoAnswerInfo getForwardNoConnectInfo getNetUse getOtgMode getSimState getTelImei getTelNetWorkType getTelNumber getTelProvider getTelQual hangupFirstCall hangupSecondCall isInCalling sendMessage setCallingOpen setCallingWaitOpen setDataFlow setForwardAlways setForwardInBusy setForwardNoAnswer setForwardNoConnect setOtgMode startTelQualTimer stopTelQualTimer'.split(),
'JSUserCenterCommonProxy': 'queryUserInfo userAvatarPath userGender userGradeKey userGradeName userIdentity userName'.split(),
'JSVolumenessProxy': 'getCurrentShowPage startVolumeThread stopVolumeThread'.split(),
'JSWifiProxy': 'getState getWifiQual onGetWifiPassWd startWifiQualTimer stopWifiQualTimer wifiPageBackButtonClicked'.split(),
'JSystemInfoProxy': 'getAdbEnable getAvailableSpace getCommonParams getCompanyMainBody getDeviceName getDeviceSKUInfo getDeviceType getHandedness getMacInfo getNetCodeId getSKUCfg getSKUSerial getSNInfo getShakeControlScanModeEnabled getStorageInfo getSwitchScanModeEnabled getSystemFlashSize getSystemTime getUUIDInfo getVersion setAdbEnable setHandedness updateCurrentSystemTime'.split(),
}
MODULES = {'global':'JSGlobalProxy','headCamera':'JSHeadCameraProxy','httpbridge':'JSHttpBridgeProxy','logmanager':'JSLogManagerProxy','soundPlayer':'JSSoundPlayerProxy','bluetooth':'JSBlueToothProxy','brightness':'JSBrightnessProxy','buttonEvent':'JSButtonEventModuleProxy','gsensor':'JSGsensornessProxy','lte':'JSLteProxy','systemInfo':'JSystemInfoProxy','tel':'JSTelProxy','volume':'JSVolumenessProxy','wifi':'JSWifiProxy','userCenterCommon':'JSUserCenterCommonProxy','yStrUtils':'JSStrUtilsProxy'}
# token patterns (identifier-like runs) from bytecode
TOK = re.compile(rb'[A-Za-z_$][A-Za-z0-9_$]{3,}')
rows = []
mod_pkg = Counter(); cls_pkg = Counter()
for d in DIRS:
    full = os.path.join(ROOT, d)
    if not os.path.isdir(full): continue
    for fn in sorted(os.listdir(full)):
        if not fn.endswith('.amr'): continue
        p = os.path.join(full, fn)
        rel = d + '/' + fn
        appid = fn[:-4]
        hits = set(); mods = set(); njs = 0; bytes_read = 0
        try:
            z = zipfile.ZipFile(p)
            for info in z.infolist():
                if not info.filename.endswith('.js.bin'): continue
                if info.file_size > 12 * 1024 * 1024: continue
                data = z.read(info)
                njs += 1; bytes_read += len(data)
                toks = set(m.group().decode('latin1') for m in TOK.finditer(data))
                for cls, names in METHODS.items():
                    for nm in names:
                        if nm in toks: hits.add((cls, nm))
                for lit in MODULES:
                    if lit in toks: mods.add(lit)
        except Exception as e:
            rows.append((rel, appid, -1, 0, '', '', 'ERR:' + type(e).__name__)); continue
        bycls = defaultdict(list)
        for cls, nm in sorted(hits): bycls[cls].append(nm)
        for cls in bycls: cls_pkg[cls] += 1
        for m in mods: mod_pkg[m] += 1
        mod_s = ','.join(sorted(mods))
        m_s = ';'.join('%s:%s' % (cls, ','.join(ns)) for cls, ns in sorted(bycls.items()))
        rows.append((rel, appid, njs, len(hits), mod_s, len(bycls), m_s))
print('# server rootfs_x presetpkgs lexical scan. NOT runtime calls; token hits only.')
print('# columns: pkg_rel | appid | js_bin_count | method_name_hits | module_literal_hits | classes_with_hits | per_class_methods')
for r in rows:
    print('%s | %s | %d | %d | %s | %d | %s' % r)
print('# SUMMARY packages=%d' % len(rows))
print('# module_literal_pkg_counts: ' + json.dumps(dict(mod_pkg), ensure_ascii=False, sort_keys=True))
print('# class_pkg_counts: ' + json.dumps(dict(cls_pkg), ensure_ascii=False, sort_keys=True))