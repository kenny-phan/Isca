# neptune case
import os

import numpy as np

from isca import IscaCodeBase, DiagTable, Experiment, Namelist, GFDL_BASE

NCORES = 64

# a CodeBase can be a directory on the computer,
# useful for iterative development
cb = IscaCodeBase.from_directory(GFDL_BASE)

# or it can point to a specific git repo and commit id.
# This method should ensure future, independent, reproducibility of results.
# cb = DryCodeBase.from_repo(repo='https://github.com/isca/isca', commit='isca1.1')

# compilation depends on computer specific settings.  The $GFDL_ENV
# environment variable is used to determine which `$GFDL_BASE/src/extra/env` file
# is used to load the correct compilers.  The env file is always loaded from
# $GFDL_BASE and not the checked out git repo.

# create an Experiment object to handle the configuration of model parameters
# and output diagnostics
exp = Experiment('neptune_test_experiment', codebase=cb)

#Tell model how to write diagnostics
diag = DiagTable()
diag.add_file('atmos_daily', 30, 'days', time_units='days')
# every 1 days, output
#Tell model which diagnostics to write
diag.add_field('dynamics', 'ps', time_avg=True)
diag.add_field('dynamics', 'bk')
diag.add_field('dynamics', 'pk')
diag.add_field('dynamics', 'ucomp', time_avg=True)
diag.add_field('dynamics', 'vcomp', time_avg=True)
diag.add_field('dynamics', 'temp', time_avg=True)
diag.add_field('dynamics', 'vor', time_avg=True)
diag.add_field('dynamics', 'div', time_avg=True)

diag.add_field('two_stream', 'olr', time_avg=True)

exp.diag_table = diag

#Empty the run directory ready to run
exp.clear_rundir()

#s Namelist changes from default values
exp.namelist = namelist = Namelist({
    'main_nml': {
     'days'   : 30,	
     'hours'  : 0,
     'minutes': 0,
     'seconds': 0,			
     'dt_atmos':30, #s
     'current_date' : [1,1,1,0,0,0],
     'calendar' : 'no_calendar'
    },

    'idealized_moist_phys_nml': {
        'do_damping': True, # applies 
        'turb':True, # enable vertical diffusion
        'mixed_layer_bc':True, # toggles mixed_layer_mod, which updates sea surface temperature
        'do_virtual' :False, # virtual temp included in vert diffusion module?
        'do_simple': True, # simple calculation of humidity 
        'roughness_mom':3.21e-05, # roughness length for surface momentum exchange
        'roughness_heat':3.21e-05,# roughness length for surface heat exchange
        'roughness_moist':3.21e-05, # roughness length for surface moisture exchange    
        'two_stream_gray':  True, #Use grey radiation
        'do_rrtm_radiation':  False, #Don't use RRTM bc grey already used
        'convection_scheme':  'dry', #Use the dry convection scheme of Schneider & Walker
        'do_lscale_cond': False, #Consistent with dry convection scheme - this planet has no moisture physics
        'gp_surface':  True, #Use the giant-planet option for the surface, meaning it's not a mixed layer, and applies energy conservation and a bottom-boundary heat flux
        'mixed_layer_bc':  False, #Don't use the mixed-layer surface
                   
    },

    'vert_turb_driver_nml': {
        'do_mellor_yamada': False,     # default: True mellor-yamada or generalized diffusivity scheme
        'do_diffusivity': True,        # default: False
        'do_simple': True,             # default: False
        'constant_gust': 0.0,          # default: 1.0 gustiness value
        'use_tau': False # if true data at tau (u, v, t, q) used, if false dataa at tau+1 used 
    },
    
    'diffusivity_nml': { # cant find explanation for this, but this is how all the examples are set 
        'do_entrain':False,
        'do_simple': True,
    },

    'surface_flux_nml': {
        'use_virtual_temp': False, # virtual potential temp for surface stability, or potential temp
        'do_simple': True, # approximate saturation surface specific humidity
        'old_dtaudv': True, # approximate (d surface wind stress) / (d zonal wind) approx. (d surface wind stress) / (d meridional wind)
        'diabatic_acce':  1.0, #Parameter to artificially accelerate the diabatic processes during spinup. 1.0 performs no such acceleration, >1.0 performs acceleration, i.e. higher value speeds up model spin-up time           
    },

    'atmosphere_nml': {
        'idealized_moist_model': True
    },

    #Use a large mixed-layer depth, and the Albedo of the CTRL case in Jucker & Gerber, 2017
    'mixed_layer_nml': {
        'tconst' : 60., # initial surface temperature via slab ocean calculation
        'prescribe_initial_dist':True, # set surface temp to prescribed initial dist
        'evaporation':True, # latent heat = surface latent heat + moisture diffusion flux     
    },
    
    'lscale_cond_nml': { # computes large scale condensation adjustmetns for temp and specific humidity 
        'do_simple':True, # if true, only liquid precipitation
        'do_evap':True # perform re-evaporation
    },
    
    'sat_vapor_pres_nml': {
        'do_simple':True,
        'tcmin_simple':  -223, #Make sure low temperature limit of saturation vapour pressure is low enough that it doesn't cause an error (note that this giant planet has no moisture anyway, so doesn't directly affect calculation.,
        # 'do_not_calculate': False
    },
    
    'damping_driver_nml': { # upper level momentum damping
        'do_rayleigh': True, # rayleigh friction
        'trayfric': -0.5,              # neg. value: time in *days*
        'sponge_pbottom':  50., # bottom level where rayleigh friction starts in Pa. 
        'do_conserve_energy': True, # calculate temperature tendency         
    },

    'rrtm_radiation_nml': {
        'do_read_ozone':True,
        'ozone_file':'ozone_1990'
    },

    'two_stream_gray_rad_nml': {
        'rad_scheme': 'Schneider', #Use the Schneider & Liu option for the grey scheme
        'do_seasonal': False,               #Don't use seasonally-varying radiation 
        'atm_abs': 0.2,                      # shortwave optical depth at the equator, default: 0.0
        'solar_constant':  1.508, #Change solar constant aka stellar irradiance Wm^-2
        'diabatic_acce':  1.0, #Parameter to artificially accelerate the diabatic processes during spinup. 1.0 performs no such acceleration, >1.0 performs acceleration        
    },

    # FMS Framework configuration
    'diag_manager_nml': {
        'mix_snapshot_average_fields': False  # time avg fields are labelled with time in middle of window
    },

    'fms_nml': {
        'domains_stack_size': 620000000 #Setting size of stack available to model, this can be decreased when not running at a high resolution. 
    },

    'fms_io_nml': { # smth to do w files
        'threading_write': 'single',                         # default: multi
        'fileset_write': 'single',                           # default: multi
    },

    # in spectral_dynamics_nml:
# 'num_fourier':  106,
# 'num_spherical':  107,
# 'lon_max':  512,
# 'lat_max':  160,
# 'num_levels':  20,   # and delete the duplicate num_levels:40 line

    'spectral_dynamics_nml': {
        'damping_order': 4, # n where diffusion operator = laplacian^n          
        'water_correction_limit': 200.e2, # default = 0 but i see 200.e2 a lot in docs
        'reference_sea_level_press':1.0e5, # set by mean surface pressure
        'num_levels': 40, 
        'valid_range_t':[50.,800.], # valid temp range
        'initial_sphum':[2.e-6], # cold start initial value of specific humidity 
        'vert_coord_option':'even_sigma', #Use equally-spaced sigma levels
        'surf_res':0.1, #Parameter for setting vertical distribution of sigma levels
        'scale_heights' : 5.0, #Number of vertical scale-heights to include
        'exponent':2.0,#Parameter for setting vertical distribution of sigma levels
        'robert_coeff':0.03,

        # change for resolution
        'num_fourier':  85, #Number of Fourier modes
        'num_spherical':  86, #Number of spherical harmonics in triangular truncation, num_fourier+1
        'lon_max':  256, #Lon grid points
        'lat_max':  128, #Lat grid points
        'num_levels':  30, #Number of vertical levels, can be ~random
        # change for resolution ^
        
        'do_water_correction':  False, #Turn off enforced water conservation as model is dry
        'damping_option':  'resolution_dependent', #prev. exponential_cutoff, Use the high-wavenumber filter option
        'damping_order':  4,
        'damping_coeff':  1.3889e-01,
        'eddy_sponge_coeff': 1.0e10,

        #try if eddy not good enough
        'zmu_sponge_coeff': 1.0e10, # zonal mean horz. 
        'zmv_sponge_coeff': 1.0e10, # zonal mean merid.

        # 'cutoff_wn':  100, # wave number damping, should be less than num_fourier to work
        # 'initial_sphum':  0.0, #No initial specific humidity   
        # 'reference_sea_level_press':  3.0e5,     
    },
    
#     'constants_nml': {
# #Set Jupiter constants
#         'radius':  69860.0e3,
#         'grav':  26.0,
#         'omega':  1.7587e-4,
#         'orbital_period':  4332.589*86400.,
#         'PSTD':  3.0E+06,
#         'PSTD_MKS':  3.0E+05,
#         'rdgas':  3605.38,
#     },

    'constants_nml': {
#Set Planet constants
        'radius':  24764e3, # m R_eq from Seidelmann+ 2007
        'grav':  11.27, # m/s^2 
        'omega':  1.08338e-4, # rotation rate, rad /s calc: 16.11  hr/rot = 16.11  * 3600 s/rot > 2 * pi / (16.11 * 3600) rad / s = 1.08338e-4 ,  
        'orbital_period':  4332.589*86400., # keep jupiter’s orbital period?
        'PSTD':  1.0E+06, #  mean surface pressure (cgs) dyn cm^-2
        'PSTD_MKS':  1.0E+05, # mean surface pressure (SI) Pa / Nm ^-2  
        'rdgas':  3207.56 , # dry air gas content Jkg, R / avg molar mass of atmosphere
    },
 
# avg molar mass calculation (Burgdorf+ 2001):
# Neptune: He 14.9%, CH4 2%, He / (He + H2) = 26%, Assume the rest H2? H2 = 83.1
# molar mass: 2.5e-3 kg / mol, rdgas = R / molar mass = 3207.56 J / kg K


#Set parameters for near-surface Rayleigh drag
    'rayleigh_bottom_drag_nml':{
    	'kf_days':10.0, # rayleigh drag timescale
	    'do_drag_at_surface':True,
	    'variable_drag': False
	},

#Set parameters for dry convection scheme
    'dry_convection_nml': {
        'tau': 21600.,
        'gamma': 1.0, # K/km
    },

    'spectral_init_cond_nml': {
        'initial_temperature':  10., #Lower than normal initial temperature
    }
      
})


#Lets do a run!
if __name__=="__main__":
    cb.compile()  # compile the source code to working directory $GFDL_WORK/codebase

    exp.run(1, use_restart=False, overwrite_data=True, num_cores=NCORES)
    for i in range(2,11):
        exp.run(i, num_cores=NCORES)
