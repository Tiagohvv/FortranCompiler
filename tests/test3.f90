module ode1d
use types, only: dp, pi
use utils, only: stop_error
implicit none
private
public integrate, normalize, parsefunction, get_val, rk4step, eulerstep, &
        rk4step2, get_midpoints, rk4_integrate, rk4_integrate_inward, &
        rk4_integrate_inward2, rk4_integrate3, rk4_integrate4, &
        rk4_integrate_inward4

contains

subroutine get_val(...)
...
end subroutine
...

end module
