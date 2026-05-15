      INTEGER FUNCTION POW(BASE, EXP)
      INTEGER BASE, EXP, I, RES
      RES = 1
      DO 10 I = 1, EXP
        RES = RES * BASE
10    CONTINUE
      POW = RES
      RETURN
      END
