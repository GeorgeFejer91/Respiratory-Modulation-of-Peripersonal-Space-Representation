"""Session-adjusted Gaussian likelihood for paired PPS response curves."""

import numpy as np
from scipy import optimize, special

from common import DISTANCES, EFFECT_WEIGHTS

WIDTH_MIN, WIDTH_MAX = .04, 1.5
SHARP_MIN, SHARP_MAX = 1/(4*WIDTH_MAX), 1/(4*WIDTH_MIN)
MODELS = ("constant", "linear", "log_distance", "vary_midpoint", "vary_sharpness", "vary_both")


def adjusted_cells(frame, held=None):
    keys = ["person", "cell", "family", "probe"]
    mask = frame.family.eq("AT") & frame.probe.eq(held)
    train = frame.loc[~mask].copy()
    g = train.groupby(keys)[["time", "rt"]]
    centered = train[["time", "rt"]] - g.transform("mean")
    train["tt"] = centered.time**2
    train["ty"] = centered.time*centered.rt
    sums = train.groupby("person")[["tt", "ty"]].sum()
    slopes = sums.ty/sums.tt
    train["res2"] = (centered.rt-centered.time*train.person.map(slopes))**2
    bins = train.groupby(["person", "family"]).agg(tt=("tt","sum"), rss=("res2","sum"), n=("rt","size"))
    bins["df"] = bins.n-train.groupby(keys).size().groupby(["person","family"]).size()-1
    bins["var"] = bins.rss/bins.df
    tv = (bins["var"]*bins.tt).groupby("person").sum()/sums.tt**2
    moments = frame.groupby(keys).agg(t=("time", "mean"), y=("rt", "mean"), n=("rt", "size"))
    at = moments.xs("AT",level="family")
    base = frame[frame.family.eq("Baseline")].groupby(["person","cell"]).agg(
        bt=("time", "mean"), by=("rt", "mean"), bn=("rt", "size"))
    merged = at.join(base)
    roster = slopes.index
    target_index = merged.index.get_level_values("person")
    t = merged.t-merged.bt
    y = merged.y-merged.by-t*target_index.map(slopes)
    counts = merged.n.to_numpy().reshape(-1,4,5)
    variance_at = bins.xs("AT",level="family")["var"].reindex(roster).to_numpy()
    variance_baseline = bins.xs("Baseline",level="family")["var"].reindex(roster).to_numpy()
    baseline_n = base.bn.to_numpy().reshape(-1,4)
    if not (np.all(counts>0) and np.all(baseline_n>0) and np.all(bins["var"].gt(0)) and np.all(tv.gt(0))):
        raise ValueError("The joint likelihood requires complete cells and positive nuisance variances.")
    if len(merged) != len(roster)*20:
        raise ValueError("Expected exactly five AT probes in each of four participant cells.")
    return dict(y=y.to_numpy().reshape(-1,4,5), variance=variance_at[:,None,None]/counts,
                shared=variance_baseline[:,None]/baseline_n, time=t.to_numpy().reshape(-1,4,5),
                time_variance=tv.to_numpy(), time_slopes=slopes.to_numpy(), people=roster.to_numpy())


def gaussian_log_likelihood(y, q, variance, shared, time, time_variance, offset, amplitude, offset_sd, amp_sd):
    """Integrate Gaussian cell and person effects using rank-one covariance updates."""
    inv = 1/variance[:,None,:,:]
    share = (shared + offset_sd**2)[:,None,:]
    log_cell = np.log(variance).sum(axis=-1)[:,None,:] + np.log1p(share*inv.sum(axis=-1))
    c = share/(1+share*inv.sum(axis=-1))
    error = y[:,None,:,:] - offset - amplitude*q[None,:,:,:]
    t = time[:,None,:,:]
    q = q[None,:,:,:]

    def inner(a,b):
        inv_a = inv*a
        return (inv_a*b).sum(axis=-1)-c*inv_a.sum(axis=-1)*(inv*b).sum(axis=-1)

    qq, eq, tq = inner(q,q), inner(error,q), inner(t,q)
    c2 = amp_sd**2/(1+amp_sd**2*qq)
    ee = (inner(error,error)-c2*eq*eq).sum(axis=-1)
    et = (inner(error,t)-c2*eq*tq).sum(axis=-1)
    tt = (inner(t,t)-c2*tq*tq).sum(axis=-1)
    dt = 1+time_variance[:,None]*tt
    logdet = (log_cell+np.log1p(amp_sd**2*qq)).sum(axis=-1)+np.log(dt)
    quadratic = ee-time_variance[:,None]*et**2/dt
    return -.5*(logdet+quadratic+np.log(2*np.pi)*y.shape[1]*y.shape[2])


class CurveLikelihood:
    def __init__(self, cells, axis, model, nodes=11, wide=False, omit=None):
        self.axis_cm = DISTANCES[axis][::-1].copy()
        self.span = float(np.ptp(self.axis_cm))
        self.x = (self.axis_cm-self.axis_cm.min())/self.span
        self.model = model
        self.has_shape = model.startswith("vary_")
        self.na = (4 if model in ("vary_midpoint","vary_both") else 1) if self.has_shape else 0
        self.nw = (4 if model in ("vary_sharpness","vary_both") else 1) if self.has_shape else 0
        self.keep = np.arange(5) != omit if omit is not None else np.ones(5,dtype=bool)
        self.cells = cells
        self.nodes, self.node_weights = np.polynomial.hermite.hermgauss(nodes)
        self.log_weights = np.log(self.node_weights/np.sqrt(np.pi))
        shape_bounds = ([(-1.5,2.5) if wide else (-.8,1.8)]*self.na + [(SHARP_MIN,SHARP_MAX)]*self.nw
                        + [(0.,.55)]) if self.has_shape else []
        self.bounds = shape_bounds+[(-2.,2.),(0.,2.)]+([(-3.,3.),(0.,2.)] if model != "constant" else [])
        self.wide = wide

    def initial(self, midpoint=.45, sharp=1.5, amp=.22):
        structure = [midpoint]*self.na+[sharp]*self.nw+[.12] if self.has_shape else []
        return np.array(structure+[-.18,.25]+([amp,.25] if self.model != "constant" else []))

    def unpack(self, params, keep):
        if self.has_shape:
            midpoint = np.broadcast_to(params[:self.na],(4,))
            sharpness = np.broadcast_to(params[self.na:self.na+self.nw],(4,))
            mid = midpoint + np.sqrt(2.)*params[self.na+self.nw]*self.nodes[:,None]
            q = special.expit((self.x[keep][None,None,:]-mid[:,:,None])*4*sharpness[None,:,None])-.5
            offset, offset_sd, amp, amp_sd = params[-4:]
            return q, offset, amp, offset_sd, amp_sd
        axis = np.log(self.axis_cm) if self.model == "log_distance" else self.axis_cm
        basis = np.zeros(5) if self.model=="constant" else (axis-axis.min())/np.ptp(axis)-.5
        q = np.broadcast_to(basis[keep],(1,4,int(keep.sum())))
        if self.model == "constant":
            return q, params[0], 0., params[1], 0.
        return q, params[0], params[2], params[1], params[3]

    def log_density(self, params, *, full=False):
        keep = np.ones(5,dtype=bool) if full else self.keep
        q, offset, amp, offset_sd, amp_sd = self.unpack(params, keep)
        data = self.cells
        ll = gaussian_log_likelihood(data["y"][..., keep]/100, q, data["variance"][...,keep]/1e4,
            data["shared"]/1e4, data["time"][...,keep], data["time_variance"]/1e4, offset, amp, offset_sd, amp_sd)
        return special.logsumexp(ll+self.log_weights[None,:],axis=1) if self.has_shape else ll[:,0]

    def objective(self, params):
        return -self.log_density(params).sum()

    def fit(self, starts=None, constraint=None, maxiter=150):
        if starts is None:
            starts = [self.initial()]
            if self.has_shape:
                starts.extend((self.initial(.20,.65,.14),self.initial(.70,2.20,-.16)))
        method = "SLSQP" if constraint is not None else "L-BFGS-B"
        options = dict(maxiter=maxiter, ftol=2e-8)
        results = [optimize.minimize(self.objective, start, bounds=self.bounds, method=method, options=options,
                                    constraints=(() if constraint is None else constraint)) for start in starts]
        if constraint is not None:
            feasible = [r for r in results if np.max(np.abs(constraint.A @ r.x-constraint.lb))<1e-5]
        else:
            feasible = results
        solutions = [r for r in feasible if np.isfinite(r.fun)]
        if not solutions:
            raise RuntimeError(f"No finite feasible likelihood fit for {self.model}.")
        result = min(solutions,key=lambda r:r.fun)
        return result, [dict(objective=float(r.fun), converged=bool(r.success), iterations=int(r.nit),
                             message=str(r.message)) for r in results]

    def effect_vector(self, quantity, effect):
        weight = EFFECT_WEIGHTS[effect]
        vector = np.zeros(len(self.bounds))
        if quantity == "midpoint_cm":
            vector[:self.na] = self.span*(weight if self.na == 4 else weight.sum())
        else:
            vector[self.na:self.na+self.nw] = (weight if self.nw == 4 else weight.sum())/self.span
        return vector

    def edge_flags(self, params):
        return [i for i,(v,(lower,upper)) in enumerate(zip(params,self.bounds))
                if min(v-lower, upper-v) < .001*(upper-lower)]
