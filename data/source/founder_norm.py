"""Normalise founder education and prior employers for statistics.
education strings -> canonical school + degree level. prior strings -> canonical organisation (companies only)."""
import re

SCHOOLS = [
    (r'\bMIT\b|Massachusetts Institute of Technology', 'MIT'), (r'Stanford', 'Stanford'),
    (r'UC Berkeley|University of California,? Berkeley|\bBerkeley\b', 'UC Berkeley'), (r'Carnegie Mellon|\bCMU\b', 'Carnegie Mellon'),
    (r'Harvard', 'Harvard'), (r'Princeton', 'Princeton'), (r'Caltech|California Institute of Technology', 'Caltech'),
    (r'Georgia Tech|Georgia Institute of Technology', 'Georgia Tech'), (r'Urbana-Champaign|\bUIUC\b', 'UIUC'),
    (r'University of Michigan', 'University of Michigan'), (r'\bNYU\b|New York University', 'NYU'), (r'Columbia', 'Columbia'),
    (r'Cambridge', 'Cambridge'), (r'Oxford', 'Oxford'), (r'Toronto', 'University of Toronto'), (r'\bETH\b', 'ETH Zurich'),
    (r'Purdue', 'Purdue'), (r'Southern California|\bUSC\b', 'USC'), (r'Cornell', 'Cornell'), (r'University of Washington', 'University of Washington'),
    (r'University of Pennsylvania|\bUPenn\b|Wharton', 'University of Pennsylvania'), (r'Waseda', 'Waseda'),
    (r'Tsinghua', 'Tsinghua'), (r'Peking University|\bPKU\b', 'Peking University'), (r'Zhejiang University', 'Zhejiang University'),
    (r'Shanghai Jiao Tong|\bSJTU\b', 'Shanghai Jiao Tong'), (r'University of Science and Technology of China|\bUSTC\b', 'USTC'),
    (r'Harbin Institute of Technology|\bHIT\b', 'Harbin Institute of Technology'), (r'Beihang', 'Beihang'),
    (r'Hong Kong University of Science and Technology|\bHKUST\b', 'HKUST'), (r'Chinese University of Hong Kong|\bCUHK\b', 'CUHK'),
    (r'Hong Kong Polytechnic', 'Hong Kong PolyU'), (r'Fudan', 'Fudan'), (r'Nanjing University', 'Nanjing University'),
    (r'Electronic Science and Technology of China|\bUESTC\b', 'UESTC'), (r'Xidian', 'Xidian'), (r'Southeast University', 'Southeast University'),
    (r'Chinese Academy of Sciences|\bCAS\b', 'Chinese Academy of Sciences'),
]
DEG = [(r'Ph\.?D|doctor', 'PhD'), (r"Master|\bM\.?S\.?c?\b|\bSM\b|\bMA\b|\bMBA\b|\bMEng\b", "Master's"),
       (r"Bachelor|\bB\.?S\.?c?\b|\bBA\b|\bBEng\b|Undergraduate", "Bachelor's")]
UNI = re.compile(r'University|Institute|College|School|Academy|\bITP\b|Polytechnic|Tech\b|\bETH\b|EPFL|\bCAS\b', re.I)
ORGS = [(r'DeepMind', 'Google DeepMind'), (r'^Google|Google X|Alphabet', 'Google'), (r'^Meta\b|Facebook|FAIR', 'Meta'),
        (r'^Tesla', 'Tesla'), (r'OpenAI', 'OpenAI'), (r'Waymo', 'Waymo'), (r'Cruise', 'Cruise'), (r'Uber', 'Uber'),
        (r'Apple', 'Apple'), (r'Amazon|AWS', 'Amazon'), (r'Microsoft', 'Microsoft'), (r'NVIDIA|Nvidia', 'NVIDIA'),
        (r'Boston Dynamics', 'Boston Dynamics'), (r'SpaceX', 'SpaceX'), (r'Huawei', 'Huawei'), (r'Baidu', 'Baidu'),
        (r'Alibaba', 'Alibaba'), (r'ByteDance', 'ByteDance'), (r'Tencent', 'Tencent'), (r'DJI', 'DJI'), (r'SenseTime', 'SenseTime'),
        (r'Horizon Robotics', 'Horizon Robotics'), (r'Intel\b', 'Intel'), (r'^AMD', 'AMD'), (r'Anduril', 'Anduril'), (r'Palantir', 'Palantir')]
JUNK = re.compile(r'startup|\bapps?\b|\bteam\b|^Own\b|^Finance\b|project|\bsold\b', re.I)


def school(e):
    for pat, name in SCHOOLS:
        if re.search(pat, e):
            return name
    for seg in re.sub(r'\(.*?\)', '', e).split(','):
        if UNI.search(seg):
            return seg.strip()
    return None


def degree(e):
    for pat, name in DEG:
        if re.search(pat, e):
            return name
    return None


def org(p):
    s = re.sub(r'\s*\(.*?\)', '', p).strip()
    if not s or JUNK.search(s) or UNI.search(s):
        return None
    for pat, name in ORGS:
        if re.search(pat, s):
            return name
    return s


def normalise(f):
    ed = f.get('education') or []
    f['schools'] = sorted({x for x in (school(e) for e in ed) if x})
    degs = {x for x in (degree(e) for e in ed) if x}
    f['degree'] = 'PhD' if 'PhD' in degs else "Master's" if "Master's" in degs else "Bachelor's" if "Bachelor's" in degs else None
    f['orgs'] = list(dict.fromkeys(x for x in (org(p) for p in (f.get('prior') or [])) if x))
    return f
