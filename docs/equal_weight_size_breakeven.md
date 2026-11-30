# Equal-weight and size-bucket break-evens

Stated missing-trade cost is 20 basis points. Recorded fill is executed/covered.

## IEX equal-weight vs share-weight

          weighting    cm_bps     cf_bps    f_low   f_high  pstar_cn20  qstar_recorded  reject_recorded
     share_weighted 15.141360   5.809957 0.003421 0.961221    0.342398      100.075597             True
equal_weight_symbol 77.890006 -42.344755 0.003421 0.961221         NaN             NaN             True

## By notional size

venue  order_size_lower     cm_bps     cf_bps    f_low   f_high  ioc_fill  pstar_cn20  reject_recorded
  IEX                 0  75.132789 -16.667093 0.010566 0.998533  0.196632         NaN             True
  IEX               250  38.451720  15.420243 0.007536 0.993619  0.227511         NaN             True
  IEX              1000  18.716390   8.064151 0.006347 0.953499  0.144689    0.107542             True
  IEX              5000  13.895677   4.477686 0.003993 0.927925  0.118919    0.393261             True
  IEX             10000  13.835415   4.464309 0.002701 0.947463  0.110463    0.396801             True
  IEX             20000  13.336628   3.546269 0.001586 0.973103  0.098367    0.404976             True
  IEX             50000  12.011993   3.520451 0.002000 0.986543  0.068604    0.484722             True
  IEX            200000  11.877010   3.267461 0.006120 0.978282  0.030902    0.485461             True
 NYSE                 0 174.479065 -76.350989 0.046541 0.046802  0.150694         NaN             True
 NYSE               250  33.752985   9.151196 0.049571 0.049787  0.132281         NaN             True
 NYSE              1000  15.593280   6.590349 0.054244 0.054437  0.132929    0.328623             True
 NYSE              5000  11.046556   5.480513 0.038811 0.039027  0.145623    0.616650             True
 NYSE             10000   9.888353   4.897939 0.040981 0.041328  0.149772    0.669554             True
 NYSE             20000   9.690604   5.110861 0.024868 0.025256  0.129101    0.692411             True
 NYSE             50000  10.106183   5.586773 0.013382 0.013882  0.079187    0.686440             True
 NYSE            200000   9.337397   4.383557 0.017466 0.019473  0.009332    0.682780             True
