"""합성 난간 두 개를 SH0 PLY로 쓰고, 파일에서 다시 읽어 기준 뷰를 렌더한다."""
from pathlib import Path
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
DC = 0.28209479177387814
FIELDS = ("x y z nx ny nz f_dc_0 f_dc_1 f_dc_2 opacity scale_0 scale_1 scale_2 rot_0 rot_1 rot_2 rot_3").split()
DT = np.dtype([(name, "<f4") for name in FIELDS])
RAIL, IRON, BASE = (0.52, 0.76, 0.76), (0.32, 0.62, 0.64), (0.70, 0.68, 0.61)

# 직접 지정한 행. 중심과 세 축 sigma, 상수색, 불투명도. 모든 회전은 항등이다.
LITERAL = [
    ((0,0,1.05),(1.46,.043,.043),RAIL,.98),
    ((0,0,.24),(1.44,.036,.036),IRON,.96),
    ((-1.89,0,.55),(.054,.054,.39),RAIL,.97),
    ((0,0,.55),(.054,.054,.39),RAIL,.97),
    ((1.89,0,.55),(.054,.054,.39),RAIL,.97),
    ((-1.51,0,.65),(.022,.022,.28),IRON,.96),
    ((-1.14,0,.65),(.022,.022,.28),IRON,.96),
    ((-.76,0,.65),(.022,.022,.28),IRON,.96),
    ((-.38,0,.65),(.022,.022,.28),IRON,.96),
    ((.38,0,.65),(.022,.022,.28),IRON,.96),
    ((1.14,0,.65),(.022,.022,.28),IRON,.96),
    ((1.51,0,.65),(.022,.022,.28),IRON,.96),
    ((-1.89,0,.04),(.115,.095,.045),BASE,.99),
    ((0,0,.04),(.115,.095,.045),BASE,.99),
    ((1.89,0,.04),(.115,.095,.045),BASE,.99),
]

def cylinder(start, end, radius, color, step=.055, ring_count=8):
    """축 방향과 둘레를 샘플링해 같은 원형 부재의 곡면을 Gaussian으로 묘사한다."""
    start, end = np.array(start), np.array(end)
    axis = (end - start) / np.linalg.norm(end - start)
    side = np.array([0.,1.,0.])
    other = np.cross(axis,side)
    positions = np.linspace(start,end,1 + math.ceil(np.linalg.norm(end-start)/step))
    axial_sigma = .70 * np.linalg.norm(positions[1]-positions[0])
    radial_sigma = max(.006, .66 * 2 * math.pi * radius / ring_count)
    scales = radial_sigma + np.abs(axis) * (axial_sigma - radial_sigma)
    sun = np.array([-.34,-.69,.64])
    for position in positions:
        for k in range(ring_count):
            theta = k * 2 * math.pi / ring_count
            n = side*math.cos(theta) + other*math.sin(theta)
            shade = .72 + .28*max(0.,n@sun)
            yield position+radius*n, scales, np.array(color)*shade, .84

def procedural():
    out = []
    for height, r, c in [(1.05,.045,RAIL),(.24,.028,IRON)]:
        out.extend(cylinder((-1.93,0,height),(1.93,0,height),r,c))
    for x in [-1.89,0.,1.89]:
        out.extend(cylinder((x,0,.03),(x,0,1.07),.046,RAIL))
        out.extend(cylinder((x,0,.012),(x,0,.08),.094,BASE,.025,12))
    # 오른쪽 경간 한 칸은 양쪽 표본에서 모두 비운다.
    for x in [-1.51,-1.14,-.76,-.38,.38,1.14,1.51]:
        out.extend(cylinder((x,0,.24),(x,0,1.05),.018,IRON))
    return out

def save_ply(path, rows):
    values = np.zeros(len(rows), DT)
    for i,(xyz,scales,rgb,alpha) in enumerate(rows):
        dc = (np.asarray(rgb)-.5)/DC
        values[i] = (*xyz,0.,0.,0.,*dc,math.log(alpha/(1-alpha)),*np.log(scales),1.,0.,0.,0.)
    header = ["ply","format binary_little_endian 1.0",f"element vertex {len(values)}"]
    header += [f"property float {n}" for n in FIELDS] + ["end_header",""]
    path.write_bytes("\n".join(header).encode("ascii")+values.tobytes())

def read_ply(path):
    header,data=path.read_bytes().split(b"end_header\n",1)
    lines=header.decode().splitlines()
    assert lines[1]=="format binary_little_endian 1.0"
    assert [l.split()[-1] for l in lines if l.startswith("property ")]==FIELDS
    rows=np.frombuffer(data,DT)
    assert len(rows)==int(lines[2].split()[-1])
    def cols(names):
        return np.column_stack([rows[n] for n in names])
    xyz=cols(["x","y","z"])
    rgb=.5+DC*cols([f"f_dc_{i}" for i in range(3)])
    sig=np.exp(cols([f"scale_{i}" for i in range(3)]))
    alpha=1/(1+np.exp(-rows["opacity"]))
    q=cols([f"rot_{i}" for i in range(4)])
    assert np.allclose(q,[1,0,0,0]) and np.isfinite(sig).all() and (sig>0).all()
    return xyz,rgb,sig,alpha

def render(scene,eye,width=500,height=199):
    """이 fixture의 항등 quaternion용 pinhole covariance 투영과 back-to-front alpha 합성."""
    xyz,rgb,sigma,alpha=scene
    eye=np.asarray(eye)
    forward=np.array([0,0,.52])-eye
    forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right)
    down=np.cross(forward,right)
    cam=np.array([right,down,forward])
    points=(xyz-eye)@cam.T
    focal=526.
    frame=np.zeros((height,width,3))+np.array([.075,.11,.14])
    for i in np.argsort(points[:,2])[::-1]:
        x,y,z=points[i]
        if z<=0: continue
        center=np.array([width*.5+focal*x/z,height*.5+focal*y/z])
        jac=focal/z*np.array([[1,0,-x/z],[0,1,-y/z]])
        proj=jac@cam
        cov=(proj*(sigma[i]**2))@proj.T + .22*np.eye(2)
        span=3.2*np.sqrt(np.diag(cov))
        lo=np.maximum(np.floor(center-span).astype(int),[0,0])
        hi=np.minimum(np.ceil(center+span).astype(int)+1,[width,height])
        if np.any(hi<=lo): continue
        patch=frame[lo[1]:hi[1],lo[0]:hi[0]]
        ys,xs=np.ogrid[lo[1]:hi[1],lo[0]:hi[0]]
        dx,dy=xs-center[0],ys-center[1]
        inv=np.linalg.inv(cov)
        sq=inv[0,0]*dx**2+2*inv[0,1]*dx*dy+inv[1,1]*dy**2
        weight=(alpha[i]*np.exp(-.5*sq)*(sq<=3.2**2))[:,:,None]
        patch[:]=patch*(1-weight)+rgb[i]*weight
    return Image.fromarray(np.uint8(255*np.clip(frame,0,1)))

def preview(scenes):
    bg=(242,241,237);ink=(33,46,50)
    sheet=Image.new("RGB",(1036,530),bg)
    draw=ImageDraw.Draw(sheet)
    def font(size):
        custom=os.environ.get("SPLAT_LABEL_FONT")
        if custom:
            return ImageFont.truetype(custom,size)
        for face,index in [("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",1),
                           ("/System/Library/Fonts/AppleSDGothicNeo.ttc",0),
                           ("C:/Windows/Fonts/malgun.ttf",0)]:
            if Path(face).is_file():
                return ImageFont.truetype(face,size,index=index)
        raise RuntimeError("PNG 라벨용 한글 폰트 경로를 SPLAT_LABEL_FONT에 지정하세요. PLY는 먼저 저장됩니다.")
    for j,(title,scene) in enumerate(zip(["수치 직접 지정","코드로 곡면에 배치"],scenes)):
        left=12+512*j
        draw.text((left,3),title,fill=ink,font=font(24))
        draw.text((left,39),f"SH0   ·   {len(scene[0]):,} splats",fill=(68,83,85),font=font(16))
        for k,eye in enumerate([(0.,-5.7,1.45),(3.6,-4.,1.65)]):
            top=69+224*k
            sheet.paste(render(scene,eye),(left,top))
            draw.text((left,top+199),["정면","사선"][k],fill=ink,font=font(14))
    sheet.save(ROOT/"rail-splat-views.png")

if __name__=="__main__":
    files=[ROOT/"rail-literal.ply",ROOT/"rail-procedural.ply"]
    for path,rows in zip(files,[LITERAL,procedural()]):
        save_ply(path,rows)
    scenes=[read_ply(p) for p in files]
    preview(scenes)
    print([(p.name,len(scene[0])) for p,scene in zip(files,scenes)])
