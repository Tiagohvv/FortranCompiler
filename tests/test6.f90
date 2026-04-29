program
l1 = 1
l2 = x/l1

   do while ( abs(l1 - l2) > 1e-10 )           
      l1 = (l1 + l2)/2.0
      l2 = x/l1
   end do

end   