# 个人信息

- 身体信息: 男 31岁 体重55kg
- 目标: 提高ftp
- 设备: 骑行台

# ftp测试

| 时间 | 建议FTP |
|---|---:|
| 2月13日首次测试 | **132(143)W** (首测中断,FTP未验证) |
| 5月10日 | **CP20 162(172)W** |
| 7月25日 | **CP20 175(184)W** |
| 9月22日 | **CP20 183(193)W** |
| 12月12日 | **CP20 189(198)W** |
| 2月6日 | **CP20待测** |

| 8月22日 | **CP5 215W** |
| 11月14日 | **CP5 232W** |
| 1月9日 | **CP5待测** |

# 三大模型分析
## 分析日期2026-12-13
[三大模型训练分析总结](三大模型训练分析总结(2026-12-13).md)
[三大模型训练分析](三大模型训练分析(2026-12-13).md)

1. 恢复不够
2. 短板在“阈值持续耐受（TTE）”
3. 深夜开练 + 睡眠不足
4. lsd 4小时收益差,减少时长，转移到周四
5. 周三课没有余力，课型频繁换
6. 35+15（巩固持续输出）改为25*2（尝试提高功率）



## cp20 测试

0 - 5分钟：[ftp功率-5, ftp功率 + 10]
5 - 10分钟: [ftp功率+5, ftp功率 + 20] 
10 - 15分钟: [ftp功率, ftp功率 + 20] 
15 - 20分钟: [ftp功率+5, ftp功率 + 20] 

## cp5 测试

0 - 3: [ftp功率-5, ftp功率 + 20]
3 - 6: [ftp功率+5, 300]


# 训练

数据入口：[总索引](training_data/index.json) · [归档说明](training_data/README.md)

## 训练记录更新规则

- **新建计划**时保留周期和周标题，每天只写日期，如 `- 2026-12-14`。不预填课程、通勤、RHR、HRV、Sleep、冒号或分隔符。
- **收到“已更新”后**，助手先检查本地改动，再执行 `git pull --ff-only`，核对新增或修改的日志和FIT，按[归档说明](training_data/README.md)归档并分析。同步受阻时保留本地内容。
- **填写实绩**时按北京时间对应到训练日期，保留已填写的训练、功率、通勤、恢复数据及FIT链接。缺少的项目直接省略。
- **补充说明**仅在训练完成且本人已回答该次训练的相关问题后，由助手根据回答简记体感、余力、暂停原因或补给等。说明放在功率之后、通勤和恢复数据之前。没有回答就省略说明及其分隔符，不根据FIT猜测体感或原因。本人更正后替换原说明。

有课后回答时用 `训练及功率 | 课后说明 | 实际记录 [fit]`，没有回答时用 `训练及功率 | 实际记录 [fit]`。只有训练和说明时，写到说明为止，行尾不留 `|`。

## 补充

碳水补给（2026-11-02）：按体重53.5kg、晚间训练、全天碳水摄入充足且训练后已有蛋白质补充安排。当前训练中每小时约40g葡萄糖＋600mL水；其他食物的碳水另计。以下为训练后第一份补充的实用起点，用于恢复肌糖原与肝糖原，单位是碳水克数，不是食物重量。

| 训练 | 课后碳水建议 | 可以先采用 |
|---|---:|---:|
| zone5：4×6min，整堂约1小时 | 40–60g | **50g** |
| 周四Zone2：60–90min | 30–50g | **40g** |
| Zone4：35＋15min，整堂约70min | 40–60g | **50g** |
| 周日LSD：2小时／3–4小时 | 40–60g／50–70g | **50g／60g** |

- **时间：**碳水在下车后约0–60min内补充即可；蛋白质可在0–2小时内，与碳水一起补。60分钟是方便执行的目标，不是硬截止时间，无须一下车先喝糖水。
- **顺序：**下车缓一缓 → 简短轻柔拉伸 → 煮面、吃面并补现有蛋白质 → 洗澡 → 洗晾衣服。先洗澡再吃也可以；若家务会拖到1–2小时后才吃，尤其长骑后，可先吃少量香蕉、面包或麦片，并计入本次课后碳水，不重复追加。
- **食物换算：**若标签均为每100g含量，30g金味燕麦（70g碳水/100g）＋50g麦片（55g碳水/100g）＝**48.5g碳水**，可用于Zone4或间歇后；100g干面通常约70–75g碳水，以实际包装为准。
- **口径：**表中已考虑训练中40g/h补糖，不再机械减去40g；这些数值不是实测糖原缺口或必须达到的门槛。课后先补一部分，随后饮食继续恢复，不需要短时间补回全部消耗。“60g/h”也不是训练后一餐的吸收上限。若数小时内还要再次进行大负荷训练，需另行安排快速恢复补给。

参考：[糖原恢复](https://pubmed.ncbi.nlm.nih.gov/27789774/)、[恢复营养](https://www.sportsdietitians.com.au/wp-content/uploads/2020/07/Recovery-Nutrition.pdf)、[营养补充时间](https://pmc.ncbi.nlm.nih.gov/articles/PMC5596471/)。

## 各区训练量
- 周一: 休息
- 周二: 休息。
- 周三: Zone5训练。
- 周四: Zone2Zone3高低端耐力骑 / 休息
- 周五: 休息。
- 周六: Zone4训练
- 周日: Zone2。

### Zone2: 60%–75% FTP 
推荐：60 - 65%

### Zone3: 75%–90% FTP 

推荐：
- 80% ~ 82% FTP       最适合长期执行
- 83%       FTP       常规最高
- 85%       FTP       状态非常好、作为独立质量课

### Zone4: 90%–105% FTP 

推荐：95%-98% 
进阶：2*(20~25) -> 30~35+15~10

### Zone5: 105%–120% FTP

推荐：
- 103%～106% FTP    4×(6-8+3)分钟        FTP专项性最好，适合长间歇
- 106%～110% FTP    4x(4-6+3)分钟	     同时提高FTP与VO₂max


# 训练

## 周07（2月9–15日）

- 2026-02-13: 首次测试 152AHR (中途离台,无完整20min功率窗,FTP未验证) [fit](bike_inside/07周_02_13_114W.fit)
- 2026-02-14: 120min 95W 136AHR (整堂暂停2.5min) [fit](bike_inside/07周_02_14_95W.fit)

## 周08（2月16–22日）

- 2026-02-17: 3×8min 120W 139AHR [fit](bike_inside/08周_02_17_120W.fit)
- 2026-02-17: 160min 94W 130AHR (整堂暂停4.5min) [fit](bike_inside/08周_02_17_94W.fit)
- 2026-02-19: 18.1+4.1+20+20min 120–121W 142AHR (累计62.3min,首部分中断) [fit](bike_inside/08周_02_19_121W.fit)
- 2026-02-21: 240min 94W 135AHR (整堂暂停10.4min) [fit](bike_inside/08周_02_21_94W.fit)

## 周09（2月23日至3月1日）

- 2026-02-23: 3×8min 133W 142AHR (整堂暂停5.2min) [fit](bike_inside/09周_02_23_2101_133W.fit)
- 2026-02-24: 3×5min 130–133W 135AHR (混合课,53.8min检测累计不等于133W工作时间) [fit](bike_inside/09周_02_24_132W.fit)

- 2026-02-28: 4×10min 133W 143AHR [fit](bike_inside/09周_02_28_133W.fit)
- 2026-03-01: 150min 91W 133AHR (整堂暂停14.4min) [fit](bike_inside/09周_03_01_91W.fit)

## 周10（3月2–8日）

- 2026-03-03: 4×15min 133W 141AHR (累计60min) [fit](bike_inside/10周_03_03_133W.fit)
- 2026-03-07: 20min 142W 139AHR (另8个短段共9.4min,不记连续30min) [fit](bike_inside/10周_03_07_142W.fit)
- 2026-03-08: 92.4min 97W 135AHR (含暂停) [fit](bike_inside/10周_03_08_97W.fit)

## 周11（3月9–15日）

- 2026-03-10: 3×10min 142W 141AHR [fit](bike_inside/11周_03_10_142W.fit)
- 2026-03-12: 120min 102W 134AHR (含暂停) [fit](bike_inside/11周_03_12_102W.fit)
- 2026-03-14: 3×8min 145–146W 143AHR [fit](bike_inside/11周_03_14_146W.fit)
- 2026-03-15: 113.2min 102W 138AHR (含暂停) [fit](bike_inside/11周_03_15_102W.fit)

## 周12（3月16–22日）

- 2026-03-17: 3×9min 146W 145AHR [fit](bike_inside/12周_03_17_146W.fit)
- 2026-03-18: 120min 102W 132AHR (含暂停) [fit](bike_inside/12周_03_18_102W.fit)
- 2026-03-21: 3×15min 142W 145AHR [fit](bike_inside/12周_03_21_142W.fit)
- 2026-03-22: 82min 102W 133AHR [fit](bike_inside/12周_03_22_102W.fit)

## 周13（3月23–29日）

- 2026-03-25: 15+5.8min 142–143W 134AHR [fit](bike_inside/13周_03_25_142W.fit)
- 2026-03-28: 3×15min 142–143W 141AHR [fit](bike_inside/13周_03_28_142W.fit)
- 2026-03-29: 120min 90W 125AHR (整堂暂停11.3min) [fit](bike_inside/13周_03_29_90W.fit)

## 周15（4月6–12日）

- 2026-04-08: 2×20min 142–143W 140AHR [fit](bike_inside/15周_04_08_143W.fit)
- 2026-04-11: 10+3.4+6.6+10+10min 152W 142AHR (累计40min,整堂暂停17.4min,不记完整4×10) [fit](bike_inside/15周_04_11_152W.fit)

## 周16（4月13–19日）

- 2026-04-14: 2×25min 143W 138AHR [fit](bike_inside/16周_04_14_143W.fit)
- 2026-04-17: 4×10min 151–152W 134AHR (整堂暂停7.3min) [fit](bike_inside/16周_04_17_152W.fit)
- 2026-04-19: 102min 91W 124AHR (含暂停) [fit](bike_inside/16周_04_19_91W.fit)

## 周17（4月20–26日）

- 2026-04-22: 2×25min 143W 137AHR [fit](bike_inside/17周_04_22_143W.fit)
- 2026-04-25: 4×10min 151–152W 135AHR (整堂暂停4.7min) [fit](bike_inside/17周_04_25_151W.fit)

## 周18（4月27日至5月3日）

- 2026-04-28: 2×25min 142–143W 137AHR [fit](bike_inside/18周_04_28_142W.fit)
- 2026-05-01: 11.8+3.2+15+15min 152W 144AHR (累计45min,首组分片,不记完整3×15) [fit](bike_inside/18周_05_01_152W.fit)

## 周19（5月4–10日）

- 2026-05-04: 2×25min 143W 134AHR [fit](bike_inside/19周_05_04_143W.fit)

## 周20（5月11–17日）

- 2026-05-13: 2×25min 148W 148AHR (整堂暂停39.4min,恢复偏长) [fit](bike_inside/20周_05_13_148W.fit)
- 2026-05-16: 20+14.1+5.3min 162–163W 148AHR (累计39.4min,第二部分分片) [fit](bike_inside/20周_05_16_162W.fit)
- 2026-05-17: 120min 105W 131AHR (整堂暂停10.2min) [fit](bike_inside/20周_05_17_105W.fit)

## 周21（5月18–24日）

- 2026-05-20: 25+14.1+10.9min 147–148W 145AHR (累计50min,第二部分中断) [fit](bike_inside/21周_05_20_147W.fit)
- 2026-05-23: 20+9.7+5.7min 162W 147AHR (另3个短段,工作累计39.2min,整堂暂停12.2min) [fit](bike_inside/21周_05_23_162W.fit)

## 周22（5月25–31日）

- 2026-05-27: 2×25min 147–148W 148AHR (整堂暂停45.9min,恢复偏长) [fit](bike_inside/22周_05_27_148W.fit)

## 23 - 26周 (FTP 162W 2026-06-01至2026-06-28)

#### 周23 (2026-06-01至2026-06-07)

- 2026-06-03: **Zone4** 25min 147W 138AHR (工作累计,多次中断) [fit](bike_inside/23周_06_03_148W.fit)
- 2026-06-04: **Zone4** 25min+分片 147W 150AHR (后半程中断,不记完整2×25) [fit](bike_inside/23周_06_04_148W.fit)
- 2026-06-07: **Zone4** 20min+10min+10min 162W 149AHR (组间恢复/暂停较长) [fit](bike_inside/23周_06_07_162W.fit)

#### 周24 (2026-06-08至2026-06-14)

- 2026-06-10: **Zone4** 25min+15min+10min 147W 137AHR (含中断,不记完整2×25) [fit](bike_inside/24周_06_10_148W.fit)
- 2026-06-14: **Zone4** 20min+10min+10min 162W 147AHR (恢复中有暂停) [fit](bike_inside/24周_06_14_162W.fit)
- 2026-06-14: **Zone2** 180min 105W 136AHR (含暂停) [fit](bike_inside/24周_06_14_105W.fit)

#### 周25 (2026-06-15至2026-06-21)

- 2026-06-17: **Zone4** 25min+20min 147W 145AHR (组间恢复5min) [fit](bike_inside/25周_06_17_147W.fit)
- 2026-06-18: **Zone2** 90min 105W 129AHR (含暂停) [fit](bike_inside/25周_06_18_105W.fit)
- 2026-06-21: **Zone4** 3×15min 162W 152AHR (第二组缺1s功率,不据此认定休息) [fit](bike_inside/25周_06_21_161W.fit)
- 2026-06-21: **Zone2** 180min 105W 139AHR (含暂停) [fit](bike_inside/25周_06_21_104W.fit)

#### 周26 (2026-06-22至2026-06-28)

- 2026-06-28: **Zone4** 10min 162W 124AHR [fit](bike_inside/26周_06_28_161W.fit)

## 27 - 30周 (FTP 162W 2026-06-29至2026-07-26)

### 每周固定结构

#### 周27

- 2026-06-29: 60RHR 56HRV Sleep4H22M
- 2026-06-30: 54RHR 65HRV Sleep5H44M
- 2026-07-01: **Zone4** 2x25min 147W(91%FTP) 54RHR 76HRV Sleep5H4M [fit](bike_inside/27周_07_01_147W.fit)
- 2026-07-02: 55RHR 66HRV Sleep5H49M
- 2026-07-03: 53RHR 63HRV Sleep5H25M
- 2026-07-04: **Zone4** 2x20min 160W(99%FTP) 39HRV Sleep?? [fit](bike_inside/27周_07_04_162W.fit)
- 2026-07-05: **Zone2** 180min 104W(64%FTP) 55RHR 74HRV Sleep6H8M [fit](bike_inside/27周_07_05_105W.fit)

#### 周28

- 2026-07-06: 49RHR 95HRV Sleep5H12M
- 2026-07-07: 50RHR 10HRV4 Sleep5H13M
- 2026-07-08: **Zone4** 2x25min 153W(94%FTP) 50RHR 77HRV Sleep5H34M [fit](bike_inside/28周_07_08_154W.fit)
- 2026-07-09: 50RHR 87HRV Sleep5H45M
- 2026-07-10: 通勤 66min KM16.5 107AHR 52RHR 76HRV Sleep4H21M
- 2026-07-11: **Zone4** 2x20min，161W(99%FTP) | 通勤 56min KM13.6 122AHR 51RHR 83HRV Sleep4H51M [fit](bike_inside/28周_07_11_161W.fit)
- 2026-07-12: 54RHR 71HRV Sleep4H30M

#### 周29

- 2026-07-13: 通勤 65min KM19 125AHR 53RHR  92HRV Sleep5H42M
- 2026-07-14: **Zone4** 2x25min 153W(94%FTP) 52RHR 65HRV Sleep6H17M [fit](bike_inside/29周_07_14_154W.fit)
- 2026-07-15: **Zone2** 240min 104W(64%FTP) 57RHR 63HRV Sleep6H56M [fit](bike_inside/29周_07_15_105W.fit)
- 2026-07-16: 通勤 79min KM21 130AHR 56RHR 49HRV Sleep6H5M
- 2026-07-17: 通勤 73min KM21 130AHR 52RHR 88HRV Sleep5H51M
- 2026-07-18: 户外骑 100min KM22.5 98 AHR48RHR 90HRV Sleep5H49M
- 2026-07-19: **Zone4** 2x20min 161W(99%FTP) 50RHR 93HRV Sleep8H30M [fit](bike_inside/29周_07_20_161W.fit)

#### 周30

- 2026-07-20: 通勤 66min KM19 124AHR 55RHR 93HRV Sleep4H32M
- 2026-07-21: 通勤 66min KM19 119AHR 62RHR 81HRV Sleep5H53M
- 2026-07-22: 通勤 65min KM19 122AHR 55RHR 86HRV Sleep6H55M
- 2026-07-23: 通勤 68min KM19 122AHR 55RHR 11HRV4 Sleep5H36M
- 2026-07-24: 通勤 64min KM19 122AHR 54RHR 96HRV Sleep7H4M
- 2026-07-25: **ftp测试** 20min 175W(184.4*95%)  52RHR 78HRV Sleep8H44M [fit](bike_inside/30周_07_25_CP20_184W.fit)
- 2026-07-26: **Zone2** 4H 105W(60%FTP)  48RHR 94HRV Sleep8H53M [fit](bike_inside/30周_07_26_105W.fit)

## 31 – 34周 (FTP 175W 2026-07-27至2026-08-23)

#### 周31

- 2026-07-27: 通勤 68min KM19 120AHR 52RHR 73HRV Sleep5H34M
- 2026-07-28: 通勤 32min KM9 117AHR 51RHR 10HRV5 Sleep5H34M
- 2026-07-29: **Zone5** 3x8min 184W(105%FTP) | 首组心率带异常，第二组中途腹胀明显，第二、三组都暂停过，没能连续骑完 | 通勤 32min KM9.4 116AHR 53RHR 94HRV Sleep6H44M [fit](bike_inside/31周_07_29_185W.fit)
- 2026-07-30: **Zone3** 90min 137W(78%FTP) | 通勤 30min KM9.4 121AHR 53RHR 68HRV Sleep5H54M [fit](bike_inside/31周_07_30_138W.fit)
- 2026-07-31:AHR 117 55RHR 10HRV5 Sleep5H34M
- 2026-08-01: **Zone4** 45min 168W(96%FTP) | 原定3×15分钟，第一组感觉不错，接着骑到45分钟 | 通勤 32min KM9.4 122AHR 47RHR 11HRV5 Sleep4H57M [fit](bike_inside/31周_08_01_168W.fit)
- 2026-08-02: **Zone2** 4hour 112W(64%FTP) | 风扇从背后吹，前段出汗多，后段头和手出汗减少。每小时喝水约600mL | 52RHR 88HRV Sleep8H [fit](bike_inside/31周_08_02_113W.fit)


#### 周32: 负荷递增(2026-08-03至2026-08-09)

- 2026-08-03: 通勤 61min KM18.5 120AHR 52RHR 47HRV Sleep4H44M
- 2026-08-04: 通勤 70min KM19 109AHR 51RHR 11HRV9 Sleep6H6M
- 2026-08-05: **Zone5** 4x6min 183W(104%FTP) | 通勤 32min KM9.4 124AHR 55RHR 91HRV Sleep6H32M [fit](bike_inside/32周_08_05_183W.fit)
- 2026-08-06: **Zone3** 80min 141W(80%FTP) | 开头暂停属于热身，中途暂停约55秒去开风扇 | 通勤 33min KM9.4 117AHR 54RHR 72HRV Sleep5H21M [fit](bike_inside/32周_08_06_141W.fit)
- 2026-08-07: 通勤 65min KM19 115AHR 55RHR 67HRV Sleep5H36M
- 2026-08-08: 通勤 33min KM9.4 113AHR 56RHR 77HRV Sleep4H47M
- 2026-08-09: **Zone4** 20.4+3.9min 168–169W 145AHR (累计24.3min,含暂停,不记完整2×20) 60RHR 57HRV Sleep8H12M [fit](bike_inside/32周_08_09_168W.fit)

#### 周33: 峰值负荷(2026-08-10至2026-08-16)

- 2026-08-10: **Zone4** 2x20min 168W(96%FTP) | 热身10分钟，工作段骑了5分多钟被打断，FIT只记录重新开始后的两组 | 通勤 65min KM19.2 122AHR 51RHR 79HRV Sleep4H44M [fit](bike_inside/33周_08_10_168W.fit)
- 2026-08-11: 通勤 68min KM19 112AHR 49RHR 65HRV Sleep5H52M
- 2026-08-12: 通勤 37min KM11 118AHR 48RHR 78HRV Sleep5H36M
- 2026-08-13: **Zone5** 4x6min 187W(106%FTP) | 通勤 44min KM11.5 114AHR 51RHR 66HRV Sleep6H58M [fit](bike_inside/33周_08_13_187W.fit)
- 2026-08-14: 53RHR 75HRV Sleep5H16M
- 2026-08-15: **Zone4** 30min 172W(98%FTP) | 在广州的阳台上骑，感觉不错，从原定2×20分钟改为1×30分钟。提高踏频后比80多转时省力 | 通勤 32min KM9.4 121AHR 52RHR 91HRV Sleep4H45M [fit](bike_inside/33周_08_15_172W.fit)
- 2026-08-16: **Zone2** 4hour 113W(64%FTP) | 全程没停脚，几次功率和踏频瞬间归零都发生在起身站骑时 | 54RHR 92HRV Sleep5H30M [fit](bike_inside/33周_08_16_114W.fit)

#### 周34: 减量周(2026-08-17至2026-08-23)

- 2026-08-17: 通勤 65min KM19 123AHR  53RHR 56HRV Sleep5H2M
- 2026-08-18: 通勤 70min KM19 105AHR  48RHR 78HRV Sleep5H50M
- 2026-08-19: **CP5激活** 25–35min | 第一次20秒，后3次各30秒 | 通勤 73min KM19 98 AHR47RHR 60HRV Sleep5H35M  [fit](bike_inside/34周_08_19_222W.fit)
- 2026-08-20: 通勤 36min KM9 102AHR 46RHR 88HRV Sleep5H55M
- 2026-08-21: 通勤 75min KM19 96 AHR 47RHR 94HRV Sleep5H32M
- 2026-08-22: **CP5测试** 5min 214W | FIT已去掉测试前的热身，测完另骑45公里 | 骑车 210min 45km 96 AHR 47RHR 95HRV Sleep6H55M  [fit](bike_inside/34周_08_23_CP5_214W.fit)
- 2026-08-23: **Zone2** 120min 114W 128AHR (无计时暂停) [fit](bike_inside/34周_08_23_114W.fit)

## 35 – 38周(FTP 175W CP5 214W 2026-08-24至2026-09-20)

### 周35: 重新加载(2026-08-24至2026-08-30)

- 2026-08-24: 48RHR 75HRV Sleep4H31M
- 2026-08-25: 通勤 70min KM19 110AHR 48RHR 88HRV Sleep5H4M
- 2026-08-26: **Zone5** 4x6min 190W(108%FTP) | 通勤 30min 9KM 122AHR 47RHR 82HRV Sleep5H21M  [fit](bike_inside/35周_08_27_190W.fit)
- 2026-08-27: **Zone3** 通勤 31min 8.6KM 116AHR 49RHR 64HRV Sleep5H25M
- 2026-08-28: 通勤 69min 19KM 107AHR 51RHR 91HRV Sleep5H40M
- 2026-08-29: **Zone4** 20min + 10min 175W(100%FTP) | 通勤 30min 9KM 121AHR 49RHR 86HRV Sleep4H39M  [fit](bike_inside/35周_08_29_175W.fit)
- 2026-08-30: 51RHR 74HRV Sleep7H31M

### 周36: 负荷递增(2026-08-31至2026-09-06)

- 2026-08-31: 51RHR 87HRV Sleep4H39M
- 2026-09-01: **Zone5**  4x6min 191W(109%FTP) | 通勤 77min 19.3KM 94AHR 48RHR 88HRV Sleep6H6M  [fit](bike_inside/36周_09_01_191W.fit)
- 2026-09-02: **Zone3**  90min 143W(81%FTP) | 900mL水加45g葡萄糖和1.5g盐，60多分钟喝完，最后20–30分钟没补给。下车时很饿、发冷，补了70–80g碳水后缓解 | 通勤 65min 19.1KM 98AHR 52RHR 75HRV Sleep5H4M  [fit](bike_inside/36周_09_02_143W.fit)
- 2026-09-03: 通勤 70min 19KM 107AHR 54RHR 66HRV Sleep6H0M
- 2026-09-04: 通勤 70min 19KM 107AHR 54RHR 81HRV Sleep6H56M
- 2026-09-05: **Zone4** 20*2 175W(100%FTP) | 140min 33KM 103AHR 53RHR 71HRV Sleep7H0M [fit](bike_inside/36周_09_05_175W.fit)
- 2026-09-06: **Zone2** 240min 116W | 每小时约600mL水、40–50g葡萄糖，约第2、3小时吃了白饭（约50g，单次或合计未说明）。结束时没有饥饿、发冷或明显乏力 | 50RHR 90HRV Sleep9H22M [fit](bike_inside/36周_09_06_117W.fit)

### 周37: 峰值负荷(2026-09-07至2026-09-13)

- 2026-09-07: 通勤 80min 19KM 97AHR 49RHR 74HRV Sleep5H33M
- 2026-09-08: 通勤 80min 23KM 114AHR 48RHR 92HRV Sleep5H56M
- 2026-09-09: **Zone5** 4x6min 194W(110%FTP) | 通勤 32min 9.53KM 119AHR 49RHR 80HRV Sleep6H10M [fit](bike_inside/37周_09_09_194W.fit)
- 2026-09-10: 通勤 72min 19KM 100AHR 50RHR 85HRV Sleep5H24M
- 2026-09-11: 通勤 72min 19KM 100AHR 49RHR 80HRV Sleep5H20M
- 2026-09-12: **Zone4** 20+17min 175W(100%FTP) | 通勤 54min 12.7KM 102AHR 54RHR 87HRV Sleep5H42M [fit](bike_inside/37周_09_12_172W.fit)
- 2026-09-13: 57RHR 66HRV Sleep8H33M

### 周38: 减量与CP20测试(2026-09-14至2026-09-20)

- 2026-09-14: **Zone3** 200min 135W(77%FTP) 150AHR | 周日长骑顺延到周一，按实际强度记Zone3。最后1个多小时膝盖轻微疼，之前骑4小时LSD时也有过 | 通勤 29min 9KM 134AHR 53RHR 58HRV Sleep4H43M [fit](bike_inside/38周_09_14_135W.fit)
- 2026-09-15: 通勤 32min 10KM 125AHR 55RHR 51HRV Sleep4H49M
- 2026-09-16: 通勤 60min 16KM 107AHR 51RHR 77HRV Sleep5H52M
- 2026-09-17: 通勤 63min 17KM 113AHR 54RHR 87HRV Sleep5H0M
- 2026-09-18: 通勤 77min 19KM 106AHR 54RHR 93HRV Sleep5H53M
- 2026-09-19: 通勤 64min 18KM 112AHR 57RHR 73HRV Sleep7H45M
- 2026-09-20: **ftp测试** 约18min 193W左右（自述，未完成） | 前15分钟均功率约194W，之后开始觉得累，因腹胀停下。次日感觉疲倦，呼吸时有轻微异样感 | 通勤 54min 12KM 96AHR 52RHR 73HRV Sleep5H18M


## 39 – 42周

### 周39: (2026-09-21至2026-09-27)

- 2026-09-21: 通勤 43min 10KM 103AHR 51RHR 90HRV Sleep5H39M
- 2026-09-22: **ftp测试** 20min 183W(193*95%) | 测试中和骑后呼吸都没周日那么急，骑后也没那么累。最后2分钟功率范围设得太窄，感觉还有一点余力 | 通勤 43min 10KM 104AHR 49RHR 101HRV Sleep6H31M [fit](bike_inside/39周_09_22_193W.fit)
- 2026-09-23: 49RHR 83HRV Sleep5H15M
- 2026-09-24: 50RHR 98HRV Sleep4H51M
- 2026-09-25: 路骑 3:24:38 80KM	157AHR(这里由于中途按了保存，所以会有两份) | 52RHR 122HRV Sleep8H10M  [fit1](bike_inside/39周_2026-09-25-01.fit) [fit2](bike_inside/39周_2026-09-25-02.fit)
- 2026-09-26: 路骑 14:52 3.31KM 177AHR | 59RHR 85HRV Sleep10H8M  [fit](bike_inside/39周_2026-09-26.fit)
- 2026-09-27: 路骑 4:26:35 102.72KM	149AHR | 67RHR 63HRV Sleep3H14M  [fit](bike_inside/39周_2026-09-27.fit)

### 周40: 通勤与国庆路骑（2026-09-28至2026-10-04）

- 2026-09-28: 通勤 81min 19KM 100AHR 49RHR 77HRV SleepHM
- 2026-09-29: 通勤 74min 20KM 106AHR 54RHR 86HRV SleepHM
- 2026-09-30: 通勤 40min 10KM 110AHR 51RHR 101HRV SleepHM
- 2026-10-01: 回家路骑 [fit](bike_inside/40周_10_01.fit)  55RHR 58HRV 
- 2026-10-02: 52RHR 86HRV 
- 2026-10-03: 咖啡路骑  51RHR 82HRV [fit](bike_inside/40周_10_03_01.fit) [fit](bike_inside/40周_10_03_02.fit)
- 2026-10-04: 路骑 60min 10KM 92AHR 49RHR 86HRV 

### 周41: 假期路骑后恢复与返台（2026-10-05至2026-10-11）

- 2026-10-05: 路骑 110min 26KM 100AHR 52RHR 75HRV 
- 2026-10-06: 爬山路骑 56RHR 87HRV [fit](bike_inside/41周_10_06.fit)
- 2026-10-07: Zone2路骑 59RHR 65HRV [fit1](bike_inside/41周_10_07_01.fit) [fit2](bike_inside/41周_10_07_02.fit)
- 2026-10-08: 通勤 46min 11KM 102AHR 49RHR 81HRV Sleep5H32M
- 2026-10-09: 通勤 66min 17KM 103AHR 52RHR 98HRV Sleep5H24M
- 2026-10-10: 通勤 62min 16KM 96AHR 51RHR 89HRV Sleep6H17M
- 2026-10-11: **Zone4** 10+5min 175W(95%FTP) | 骑到约10分钟就累了，脚有点酸，心率不高 | 53RHR 88HRV Sleep8HM [fit](bike_inside/41周_10_11_175W.fit)


### 周42: 恢复正常台子节奏，先巩固（2026-10-12至2026-10-18）

- 2026-10-12: 通勤 70min 19KM 110AHR 53RHR 81HRV Sleep4H29M
- 2026-10-13: **Zone4** 6+6min 194W(106%FTP) | 通勤 34min 18KM 118AHR 55RHR 86HRV Sleep5H45M [fit](bike_inside/42周_10_13_194W.fit)
- 2026-10-14: 通勤 35min 10KM 117AHR 55RHR 65HRV Sleep5H20M
- 2026-10-15: **Zone3** 28+35min 145W | 通勤 31min 10KM 126AHR 52RHR 73HRV Sleep6H0M [fit](bike_inside/42周_10_15_145W.fit)
- 2026-10-16: 通勤 65min 19KM 119AHR 56RHR 60HRV Sleep5H42M
- 2026-10-17: 通勤 71min 18KM 124AHR 52RHR 83HRV Sleep6H26M
- 2026-10-18: **Zone4** 35+15min 167W(91%FTP) 50RHR 87HRV Sleep9H0M [fit](bike_inside/42周_10_18_167W.fit)

## 43 – 46周（周期A，2026-10-19至2026-11-15，训练参考FTP183W）

### 周43: 调整后第1训练周(2026-10-19至2026-10-25)

- 2026-10-19: 通勤 49min 17KM 129AHR 57RHR 64HRV Sleep6H0M
- 2026-10-20: 通勤 52min 17KM 126AHR 56RHR 84HRV Sleep6H26M
- 2026-10-21: 通勤 60min 17KM 114AHR 49RHR 84HRV Sleep6H35M
- 2026-10-22: **Zone5** 4*6min 194W(106%FTP) | 热身已全部记录，末组心率略高，感觉还能再骑20–30秒 | 通勤 60min 17KM 112AHR 52RHR 81HRV Sleep6H7M [fit](bike_inside/43周_10_22_194W.fit)
- 2026-10-23: 通勤 17KM 53RHR 89HRV Sleep5H26M
- 2026-10-24: 户外骑行 80KM | 整体约Zone2，途中有爬坡，爬升200多米 | 56RHR 75HRV Sleep5H52M
- 2026-10-25: **Zone4** 35+15min 169W(92%FTP) | 51RHR 91HRV Sleep8H47M [fit](bike_inside/43周_10_25_169W.fit)


### 周44(2026-10-26至2026-11-01)

- 2026-10-26: 58RHR 78.8HRV Sleep5H14M
- 2026-10-27: 通勤 17KM 54RHR 85HRV Sleep6H23M
- 2026-10-28: **Zone5** 4*6min 197W(108%FTP) | 末组RPE 9/10 | 通勤 17KM 51RHR 86.5HRV Sleep6H41M [fit](bike_inside/44周_10_28_197W.fit)
- 2026-10-29: **Zone2** 60min 132W(72%FTP) | 轻松，比通勤略吃力，骑完和次日都没有疲劳感 | 通勤 17KM 55RHR 59.3HRV Sleep6H40M  [fit](bike_inside/44周_10_29_132W.fit)
- 2026-10-30: 通勤 17KM 57RHR 69.5HRV Sleep5H53M
- 2026-10-31: **Zone4** 35+15min 171W(93%FTP) | 末段RPE约7–8/10 | 46RHR 103.9HRV Sleep7H24M [fit](bike_inside/44周_10_31_171W.fit)
- 2026-11-01: **Zone2** 180min 119W(65%FTP) | 后半程略疲惫，次日无疲劳。每小时补水约600mL、葡萄糖40多克，途中吃了200–300克白饭和2根香蕉 | 53RHR 128.8HRV Sleep8H19M [fit](bike_inside/44周_11_01_119W.fit)

### 周45: 巩固，保持功率(2026-11-02至2026-11-08)

- 2026-11-02: 55RHR 79.4HRV Sleep6H51M
- 2026-11-03: 55RHR 74.7HRV Sleep7H14M
- 2026-11-04: **Zone5** 4*6min 199W(109%FTP) | 首组后半段腿部酸疼，末组腿和呼吸都吃力，结束无余力。组间3:59/4:05/7:35，末次因吃力主动延长（含暂停3:32），次日腿部无明显疲劳 | 57RHR 70.5HRV Sleep6H0M [fit](bike_inside/45周_11_04_199W.fit)
- 2026-11-05: **Zone2** 60min 132W(71FTP)| 通勤 19KM 55RHR 92HRV Sleep5H49M  [fit](bike_inside/45周_11_05_132W.fit)
- 2026-11-06: 54RHR 69.5HRV Sleep6H29M
- 2026-11-07: **Zone4** 35+15min 173W(94%FTP) | 骑后凌晨5点多上床，下午2点左右起床，中途醒过 | 50RHR 77.1HRV Sleep6H19M  [fit](bike_inside/45周_11_07_173W.fit)
- 2026-11-08: **Zone2** 60min 119W(65%FTP) | 骑了约1小时感到疲劳，主动结束 | 52RHR 102.8HRV Sleep8H7M  [fit](bike_inside/45周_11_08_119W.fit)

### 周46: 减量与CP5测试(2026-11-09至2026-11-15)

- 2026-11-09: 通勤 17KM 50RHR 87.4HRV Sleep5H25M
- 2026-11-10: 通勤 17KM 52RHR 89.4HRV Sleep6H20M
- 2026-11-11: **Zone5** 2*6min 199W(109%FTP) | 骑完感觉略轻松 | 通勤 17KM 52RHR 103.8HRV Sleep4H52M [fit](bike_inside/46周_11_11_119W.fit)
- 2026-11-12: 56RHR 65.9HRV Sleep5H52M
- 2026-11-13: 58RHR 76.4HRV Sleep5H26M
- 2026-11-14: **CP5** 5min 232W | 热身约10分钟，ERG模式。前4分钟难度约6分，3分多时已超过230W，末段逐渐加功率全力骑 | 47RHR 102HRV Sleep9H22M [fit](bike_inside/46周_11_14_232W.fit)
- 2026-11-15: **Zone2** 60min 119W | 55RHR 77.5HRV Sleep7H [fit](bike_inside/46周_11_15_119W.fit)

## 47 – 50周（周期B，2026-11-16至2026-12-13，训练参考FTP183W）

### 周47: 验证4×6分钟完整完成(2026-11-16至2026-11-22)

- 2026-11-16: 通勤 19KM 54RHR 68.6HRV Sleep5H47M
- 2026-11-17: 通勤 19KM 54RHR 82.7HRV Sleep6H1M
- 2026-11-18: **Zone5** 4×6min 201W(110%FTP) | 组间3:59/3:58/4:00，末组结束无余力，次日腿部无明显疲劳 | 57RHR 81.4HRV Sleep6H24M [fit](bike_inside/47周_11_18_201W.fit)
- 2026-11-19: 61RHR 54.6HRV Sleep6H2M
- 2026-11-20: 58RHR 68.3HRV Sleep5H26M
- 2026-11-21: **Zone4** 35+15min 175W | 第一组腿部6成、心肺8成，第二组腿部7成、心肺6成 | 57RHR 60.7HRV Sleep7H45M [fit](bike_inside/47周_11_21_175W.fit)
- 2026-11-22: **Zone2** 日志300min，当前FIT实测180min（时长待核）120W | 总体还可以，比之前骑1小时舒服多了 | 57RHR 44.9HRV Sleep7H36M [fit](bike_inside/47周_11_22_120W.fit)

### 周48: 尝试115%的4分钟组(2026-11-23至2026-11-29)

- 2026-11-23: 63RHR 60.1HRV Sleep6H22M
- 2026-11-24: 56RHR 82.5HRV Sleep4H38M
- 2026-11-25: **Zone5** 4min * 6 210W | 末组结束无余力，次日腿部和精神状态与平常差不多 | 59RHR 77.2HRV Sleep6H21M [fit](bike_inside/48周_11_25_210W.fit)
- 2026-11-26: 62RHR 64.2HRV Sleep6H1M
- 2026-11-27: 60RHR 74.9HRV Sleep6H26M
- 2026-11-28: **Zone4** 实测35:06+6:05（组间4:59） 179W | 52RHR 102.2HRV Sleep10H4M  [fit](bike_inside/48周_11_28_179W.fit)
- 2026-11-29: **Zone2** 180min 120W | 60RHR 75.3HRV Sleep7H55M  [fit](bike_inside/48周_11_29_120W.fit)


### 周49: 尝试30/15＋4×8分钟＋LSD(2026-11-30至2026-12-06)

- 2026-11-30: 59RHR 64.8HRV Sleep4H17M
- 2026-12-01: 57RHR 84.4HRV Sleep5H40M
- 2026-12-02: **Zone5** 13*(36s/15s) * 2 220W | 为ERG响应预留6秒，大组间恢复误设为2分钟，第二大组第7次后主动暂停40秒休息 | 60RHR 73.6HRV Sleep6H1M  [fit](bike_inside/49周_12_02_220W.fit)
- 2026-12-03: 57RHR 55.7HRV Sleep5H41M
- 2026-12-04: 58RHR 77.1HRV Sleep7H5M
- 2026-12-05: **Zone4** 4*(8+3min) 190W | 后两次组间恢复主动延长到4分钟 | 57RHR 96.1HRV Sleep5H37M   [fit](bike_inside/49周_12_05_190W.fit)
- 2026-12-06: **Zone2** 240min 115W | 最后半小时略疲劳，暂停1分53秒去上厕所，12月9日腿部已无疲劳感 | 53RHR 67.7HRV Sleep8H7M   [fit](bike_inside/49周_12_06_115W.fit)

### 周50: 减量与CP20测试(2026-12-07至2026-12-13)

- 2026-12-07: 58RHR 70.9HRV Sleep5H10M
- 2026-12-08: 54RHR 79.8HRV Sleep7H12M
- 2026-12-09: 58RHR 84.5HRV Sleep6H36M
- 2026-12-10: 57RHR 85.8HRV Sleep6H1M
- 2026-12-11: 58RHR 92.3HRV Sleep6H37M
- 2026-12-12: **ftp测试** 20分钟 198W | 64RHR 74.9HRV Sleep8H5M [fit](bike_inside/50周_12_12_198W.fit)
- 2026-12-13

## 2026年第51周至2027年第01周（2026-12-14至2027-01-10，训练参考FTP189W）

**第一轮 3+1 训练计划** · [第1周详细课表与复盘要点](training_plans/2026-12-14_2027-01-10_FTP.md) · [三大模型结论](<三大模型训练分析总结(2026-12-13).md#三大模型结论>)

**周51（12月14–20日）** 安排4堂台训，共约5小时51分钟。周一、周二、周五休息，必要通勤轻松骑。

| 日期 | 训练 | 工作段功率 | 恢复与时长 |
|---|---|---|---|
| 12月16日 周三 | Zone5 4×(6+4)min | 199W | 每组6min工作＋4min轻踩，整堂约61min |
| 12月17日 周四 | Zone2 60min | 125–130W | 提前开骑，保证睡眠 |
| 12月19日 周六 | Zone4 2×25min | 177W | 组间恢复5min，整堂约80min |
| 12月20日 周日 | Zone2 LSD 150min | 116–122W | 含热身和放松 |

**周52待定。** 周51结束后，根据四堂课的实际完成情况、组间恢复、末组余力、睡眠和次日腿感安排第二周。周53再按周52实绩调整。周01保留减量，2027年1月9日测CP5。

### 周51: 第1训练周(2026-12-14至2026-12-20)

- 2026-12-14
- 2026-12-15
- 2026-12-16
- 2026-12-17
- 2026-12-18
- 2026-12-19
- 2026-12-20

### 周52: 第2训练周(2026-12-21至2026-12-27)

- 2026-12-21
- 2026-12-22
- 2026-12-23
- 2026-12-24
- 2026-12-25
- 2026-12-26
- 2026-12-27

### 周53: 第3训练周(2026-12-28至2027-01-03)

- 2026-12-28
- 2026-12-29
- 2026-12-30
- 2026-12-31
- 2027-01-01
- 2027-01-02
- 2027-01-03

### 周01: 减量与CP5测试(2027-01-04至2027-01-10)

- 2027-01-04
- 2027-01-05
- 2027-01-06
- 2027-01-07
- 2027-01-08
- 2027-01-09
- 2027-01-10

## 2027年第02–05周（2027-01-11至2027-02-07，训练参考FTP189W）

**第二轮 3+1 衔接建议** · [课程选择与调整条件](training_plans/2026-12-14_2027-01-10_FTP.md#第二轮如何衔接)

根据第一轮完成情况和恢复调整。周六优先尝试4×8min 190W，组间统一恢复3min。周三先保留可控的4×6min，适应周六课程后再考虑用2组13×30/15s替换。周日LSD按恢复安排150–180min。周05减量，**2月6日测CP20**。

### 周02: 第1训练周(2027-01-11至2027-01-17)

- 2027-01-11
- 2027-01-12
- 2027-01-13
- 2027-01-14
- 2027-01-15
- 2027-01-16
- 2027-01-17

### 周03: 第2训练周(2027-01-18至2027-01-24)

- 2027-01-18
- 2027-01-19
- 2027-01-20
- 2027-01-21
- 2027-01-22
- 2027-01-23
- 2027-01-24

### 周04: 第3训练周(2027-01-25至2027-01-31)

- 2027-01-25
- 2027-01-26
- 2027-01-27
- 2027-01-28
- 2027-01-29
- 2027-01-30
- 2027-01-31

### 周05: 减量与CP20测试(2027-02-01至2027-02-07)

- 2027-02-01
- 2027-02-02
- 2027-02-03
- 2027-02-04
- 2027-02-05
- 2027-02-06
- 2027-02-07
