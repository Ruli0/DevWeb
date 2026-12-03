import json,numpy as np
for n in ['michael','onyx','lewis']:
    d=json.load(open(f'../3d/landmarks/{n}.json')); P=np.array(d['points'])
    ir=P[468,:2]; il=P[473,:2]; iod=np.linalg.norm(ir-il)
    oval=P[d['indices']['face_oval']]
    print(n,'iod',iod,'eyes',ir,il,'chin',P[152,:2],'forehead',P[10,:2],'sides',P[234,:2],P[454,:2],'mouth',P[13,:2],P[14,:2],P[61,:2],P[291,:2],'nose',P[1,:2],P[4,:2])
