from cost import curves, fixed, volume, p
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

fig, ax = plt.subplots(figsize=(13,7))
fig.subplots_adjust(left=.085,right=.955,bottom=.23,top=.76)
ink='#192d43'
fig.text(.06,.91,'Расходы на обработку заявок за месяц',fontsize=23,weight='bold',color=ink)
fig.text(.06,.85,'Даже при полной загрузке одного Mac mini расчётный API той же модели дешевле.',fontsize=14,color=ink)
ax.set(xscale='log',xlim=(250,850000),ylim=(0,115))
ax.set_xticks([440,1000,5000,10000,50000,100000,265845,700000],
              ['440','1 000','5 000','10 000','50 000','100 000','265 845','700 000'])
ax.set_xlabel('Решённых задач в месяц · логарифмическая шкала',labelpad=10)
ax.set_ylabel('Полные расходы, USD / месяц',labelpad=10)
ax.spines[:].set_visible(False)
ax.tick_params(which='both',length=0,pad=7,colors=ink)
ax.grid(axis='y',color='#dde5ec')
ax.axvline(volume,color=ink,ls=':')
ax.text(volume,102,'  План 440',color=ink,weight='bold')
for size,color in [('0.5','#ae4814'),('1.5','#006d77')]:
    api,v,cap=curves[size]
    cross=fixed/(api-v)
    assert cross>cap
    x=np.geomspace(250,850000,500)
    ax.plot(x,x*api,color=color,lw=3)
    ax.axvline(cap,color=color,ls=':',lw=1.4)
    ax.scatter(cap,api*cap,color=color,s=45,zorder=5)
    ax.text(cap*0.96,95,'Предел '+size+'B\n'+f'{cap:,}'.replace(',',' '),ha='right',color=color,weight='bold')
    ax.scatter(cross,cross*api,s=85,marker='x',color=color,lw=2,zorder=6)
    ax.annotate(f'≈ {round(cross):,}'.replace(',',' '),(cross,cross*api),xytext=(30 if size=='0.5' else -40,-20),textcoords='offset points',ha='center',color=color)
    xpos=12000 if size=='0.5' else 128000
    ax.text(xpos,xpos*api+5,'API '+size+'B',color=color,weight='bold',ha='right')
    ax.plot([cap,cross],[fixed+v*cap,fixed+v*cross],ls='--',color=color,lw=1.6)
    ax.plot([250,cap],[fixed+v*250,fixed+v*cap],color=ink,lw=3,zorder=4)
ax.text(900,85,'Свой сервер · обе модели ≈ $81',weight='bold',color=ink)
fig.text(.06,.09,'×  Теоретическое равенство за пределом мощности. Пунктир продолжает стоимость одного узла только для сравнения.',color=ink)
fig.text(.06,.047,'Сценарий API — $0,20 / $0,60 за миллион входных / выходных токенов. Кривая 0.5B выходит за верхнюю границу.',color=ink)
fig.savefig(p/'decision.png',dpi=160)
