#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Demangle the routing-related symbols cited by L4-05 and write simplified signatures to demangled_signatures.txt."""
import sys, os, re
sys.path.insert(0, os.path.join(os.getcwd(), 'sub_falcon', '_vendor'))
import itanium_demangler as D
SYMS = [
 '_ZN6falcon11FalconStack16startAppInternalERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEElb',
 '_ZN6falcon11FalconStack19startAppNotShowPageERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEEl',
 '_ZN6falcon11FalconStack8startAppERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEEl',
 '_ZN6falcon11FalconStack8closeAppERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEb',
 '_ZN6falcon9FalconApp5startERKSt3mapINSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES7_St4lessIS7_ESaISt4pairIKS7_S7_EEE',
 '_ZN6falcon9FalconApp10launchPageERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEESH_bl',
 '_ZN6falcon9FalconApp9closePageERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE',
 '_ZN6falcon9FalconApp13closePageByIdERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE',
 '_ZN6falcon9FalconApp15handleBackPressEv',
 '_ZN6falcon9FalconApp7popPageEv',
 '_ZN6falcon14FalconJSBridge9createAppERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE',
 '_ZN6falcon14FalconJSBridge11onCreateAppERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE',
 '_ZN6falcon14FalconJSBridge10createPageERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE',
 '_ZN6falcon14FalconJSBridge12onCreatePageERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE',
 '_ZN6falcon14FalconJSBridge10unloadPageERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEE',
 '_ZN6falcon14FalconJSBridge9onDestroyEv',
 '_ZN6falcon10FalconPage12onNewOptionsERKSt3mapINSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES7_St4lessIS7_ESaISt4pairIKS7_S7_EEE',
 '_ZN6falcon10FalconPage13onBackPressedEv',
 '_ZN6falcon9navToPageEN6JQuick2spINS_9FalconAppEEERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERKSt3mapIS9_S9_St4lessIS9_ESaISt4pairISA_S9_EEESK_l',
 '_ZN6falcon8navToAppERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES7_RKSt3mapIS5_S5_St4lessIS5_ESaISt4pairIS6_S5_EEE',
 '_ZN6falcon9closePageEN6JQuick2spINS_9FalconAppEEERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEb',
 '_ZN6falcon17ParseFalconSchemaERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERS5_S8_PSt3mapIS5_S5_St4lessIS5_ESaISt4pairIS6_S5_EEE',
]
S = 'std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char> >'
S2 = 'std::__cxx11::basic_string<char, std::char_traits<char>, std::allocator<char>>'
def simp(d):
    for s in (S, S2): d = d.replace(s, 'string')
    d = d.replace('std::allocator<std::pair<string const, string>>', 'alloc')
    d = d.replace('std::less<string>', 'less')
    d = d.replace('std::map<string, string, less, alloc>', 'map<string,string>')
    d = d.replace('std::allocator<std::pair<string const, string> >', 'alloc')
    d = d.replace('std::map<string, string, less, alloc >', 'map<string,string>')
    return d
lines = []
for s in SYMS:
    try: lines.append(simp(str(D.parse(s))))
    except Exception as e: lines.append('ERR %s %s' % (s, e))
open(sys.argv[1], 'w', encoding='utf-8').write('\n'.join(lines)+'\n')
print('\n'.join(lines))