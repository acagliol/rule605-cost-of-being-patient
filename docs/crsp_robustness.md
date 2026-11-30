# Lagged CRSP robustness

CRSP daily characteristics as of 31 December 2025, merged by ticker onto
the IEX August–September 2026 Rule 605 panel. The join is eight months
before the sample. It is a predetermined size / closing-spread control,
not a 2026 liquidity measure and not a waiting-cost estimate.

## Join

     merge  n_symbols    share
      both      10056 0.749106
 left_only       3368 0.250894
right_only          0 0.000000

## Size quintiles (1 = smallest market cap)

 group  n_symbols    cm_bps    cf_bps    f_low   f_high  pstar_cn20  reject_recorded_cn20
     1       2011 38.483871 37.982008 0.002651 0.794745         NaN                  True
     2       2011 26.709992 27.620401 0.002503 0.910246         NaN                  True
     3       2011 28.954383 10.603713 0.002165 0.971912         NaN                  True
     4       2011 18.302714  5.804459 0.002854 0.996702    0.119565                  True
     5       2011  6.887305  2.394697 0.004561 0.994296    0.744815                  True

## Closing-spread quintiles (1 = tightest Dec-2025 close)

 group  n_symbols    cm_bps    cf_bps    f_low   f_high  pstar_cn20  reject_recorded_cn20
     1       2012  3.762173  1.696156 0.004415 0.992648    0.887127                  True
     2       2011  9.978850  4.197377 0.004246 0.988912    0.634145                  True
     3       2011 23.088859  8.630779 0.002740 0.935507         NaN                  True
     4       2010 33.337759  6.794243 0.001878 0.930261         NaN                  True
     5       2011 52.559133 39.637297 0.002915 0.984343         NaN                  True

On the recorded same-day fill, every cell that has an interior break-even
still rejects patience at a stated 20 basis-point missing-trade cost.
Cells where the effective spread already exceeds 20 basis points have no
interior break-even against a completed take at that stated cost.
