# Purpose: default to stable software graphics; retain explicit D3D12 opt-in for diagnostics.
if [[ "${GC_SOFTWARE_RENDER:-1}" == 1 ]]; then
  export LIBGL_ALWAYS_SOFTWARE=1
  export GALLIUM_DRIVER=llvmpipe
else
  unset LIBGL_ALWAYS_SOFTWARE
  export GALLIUM_DRIVER="${GALLIUM_DRIVER:-d3d12}"
  export MESA_D3D12_DEFAULT_ADAPTER_NAME="${MESA_D3D12_DEFAULT_ADAPTER_NAME:-NVIDIA}"
fi
