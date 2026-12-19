"""Reject unsafe imported values and require new drift confirmation for nonpreset models."""
from dataclasses import asdict, replace
import math
import json
from core import Model, Load, preset, validate, analyze

def import_model(raw):
    d=json.loads(raw)
    if not isinstance(d,dict): raise ValueError("JSON ต้องเป็น object")
    g=d.get("group")
    if type(g) is not int or g not in (1,2,3,4): raise ValueError("Group ต้องเป็นจำนวนเต็ม 1–4")
    base=preset(g)
    # Preserve identity of each instructor group, not arbitrary imported labels.
    data=asdict(base)
    if d.get('name')!=base.name or d.get('sway_expected') is not base.sway_expected:
        raise ValueError("ชื่อหรือประเภทโครงสร้างไม่ตรงกับกลุ่ม")
    missing=set(data)-set(d)
    if missing: raise ValueError('ข้อมูล JSON ไม่ครบ: '+', '.join(sorted(missing)))
    unknown=set(d)-set(data)
    if unknown: raise ValueError("ฟิลด์ที่ไม่รู้จัก: "+", ".join(sorted(unknown)))
    optional_numeric={'psi_top_override','psi_bot_override','area_override','layer_offset'}
    int_fields={'group','bars','n','beam_count_top','beam_count_bot'}
    for k,v in d.items():
        if k in ('D','L','W'):
            if not isinstance(v,dict) or set(v)!= {'P','top','bot'}: raise ValueError(f"{k}: ต้องมี P, top, bot")
            if any(type(x) not in (int,float) or not math.isfinite(x) for x in v.values()): raise ValueError(f"{k}: ค่าต้องเป็นตัวเลขจำกัด")
            data[k]=Load(**v)
        elif k in int_fields:
            if type(v) is not int: raise ValueError(f"{k}: ต้องเป็นจำนวนเต็ม")
            data[k]=v
        elif isinstance(data[k],bool):
            if type(v) is not bool: raise ValueError(f"{k}: ต้องเป็น true/false")
            data[k]=v
        elif isinstance(data[k],str):
            if type(v) is not str: raise ValueError(f"{k}: ต้องเป็นข้อความ")
            data[k]=v
        elif k in optional_numeric and v is None:
            data[k]=None
        else:
            if type(v) not in (int,float) or not math.isfinite(v): raise ValueError(f"{k}: ต้องเป็นตัวเลขจำกัด")
            data[k]=v
    for k in ('D','L','W'):
        if isinstance(data[k],dict): data[k]=Load(**data[k])
    m=Model(**data)
    # These are UI ranges; reject inputs that would crash number widgets.
    if m.b<100 or m.h<100 or m.db<10 or m.fy<200 or m.Es<100000 or m.tie<6 or m.agg<1:
        raise ValueError("ข้อมูลอยู่นอกช่วงที่หน้าจอรองรับ")
    if m.beam_b<1 or m.beam_h<1 or m.beam_L<1 or m.lc<1 or m.lu<1 or m.V<1 or m.Ieff_ratio<.01:
        raise ValueError("ข้อมูลเรขาคณิตหรืออัตราส่วนอยู่นอกช่วงหน้าจอ")
    old=asdict(base); new=asdict(m)
    irrelevant={'sway_method','ei_method','Ieff_ratio','r_method','beta_ds','drift_current','sustained_L'}
    same=all(old[k]==new[k] for k in old if k not in irrelevant)
    m=replace(m,drift_current=bool(same and m.drift_current))
    validate_ui_model(m)
    return m

def validate_ui_model(m):
    # The assignment expressly excludes member wind cases in groups 1 and 3.
    if m.group in (1,3) and any(x != 0 for x in (m.W.P,m.W.top,m.W.bot,m.PW)):
        raise ValueError("โจทย์กลุ่ม Non-sway 1/3 ไม่กำหนด W; ใช้กลุ่ม 2/4 สำหรับกรณีลม")
    validate(m)
    return analyze(m)
