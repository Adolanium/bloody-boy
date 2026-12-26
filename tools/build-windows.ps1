# Run from PowerShell on Windows. The icon is embedded so the exe can be moved alone.
$ErrorActionPreference='Stop'
Push-Location "$PSScriptRoot/.."
try {
    New-Item -ItemType Directory -Force build | Out-Null
    $executable = Join-Path (Get-Location) 'build/Bloody Boy.exe'
    # lld-link processes LINK before Blood's default import libraries. Resolve
    # runtime symbols from static archives first, including CRT startup.
    $priorLink = $env:LINK
    try {
        $env:LINK = "libcmt.lib libvcruntime.lib libucrt.lib /NODEFAULTLIB:msvcrt /NODEFAULTLIB:vcruntime /NODEFAULTLIB:ucrt $priorLink"
        blood build bba.gui.main --release -o $executable
        if ($LASTEXITCODE) {throw 'Blood build failed'}
    } finally {
        $env:LINK = $priorLink
    }
    $imports = llvm-objdump -p $executable
    if ($LASTEXITCODE -or !($imports -match 'DLL Name:')) {throw 'Cannot verify executable imports'}
    $runtime = $imports -match 'DLL Name:\s+(vcruntime|msvcp|msvcr|ucrtbase|api-ms-win-crt)'
    if ($runtime) {throw "Unexpected dynamic runtime dependency: $runtime"}
    if (-not ('BbaResources' -as [type])) {
        Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class BbaResources {
    [DllImport("kernel32", CharSet=CharSet.Unicode, SetLastError=true)]
    public static extern IntPtr BeginUpdateResource(string path,bool clear);
    [DllImport("kernel32", CharSet=CharSet.Unicode, SetLastError=true)]
    public static extern bool UpdateResource(IntPtr h,IntPtr type,IntPtr name,ushort lang,byte[] data,uint len);
    [DllImport("kernel32", CharSet=CharSet.Unicode, SetLastError=true)]
    public static extern bool EndUpdateResource(IntPtr h,bool discard);
}
"@
    }
    $ico=[IO.File]::ReadAllBytes((Resolve-Path assets/bba.ico))
    $count=[BitConverter]::ToUInt16($ico,4)
    $group=[IO.MemoryStream]::new()
    $writer=[IO.BinaryWriter]::new($group)
    $writer.Write($ico,0,6)
    $handle=[BbaResources]::BeginUpdateResource($executable,$false)
    if (!$handle) {throw 'Cannot update executable resources'}
    $discard=$true
    try {
        for($i=0;$i -lt $count;$i++) {
            $entry=6+16*$i
            $length=[BitConverter]::ToUInt32($ico,$entry+8)
            $offset=[BitConverter]::ToUInt32($ico,$entry+12)
            $data=[byte[]]::new($length)
            [Array]::Copy($ico,$offset,$data,0,$length)
            if (![BbaResources]::UpdateResource($handle,3,($i+1),0,$data,$length)) {throw 'Cannot embed icon'}
            $writer.Write($ico,$entry,12)
            $writer.Write([uint16]($i+1))
        }
        if (![BbaResources]::UpdateResource($handle,14,1,0,$group.ToArray(),$group.Length)) {throw 'Cannot embed icon group'}
        $discard=$false
    } finally {
        $writer.Dispose()
        if (![BbaResources]::EndUpdateResource($handle,$discard)) {throw 'Cannot finalize executable'}
    }
} finally { Pop-Location }
