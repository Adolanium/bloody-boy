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
    [DllImport("kernel32", CharSet=CharSet.Unicode)]
    static extern IntPtr LoadLibraryEx(string file,IntPtr reserved,uint flags);
    [DllImport("kernel32", CharSet=CharSet.Unicode)]
    static extern IntPtr FindResource(IntPtr module,IntPtr name,IntPtr type);
    [DllImport("kernel32")] static extern IntPtr LoadResource(IntPtr module,IntPtr res);
    [DllImport("kernel32")] static extern IntPtr LockResource(IntPtr data);
    [DllImport("kernel32")] static extern int SizeofResource(IntPtr module,IntPtr res);
    [DllImport("kernel32")] static extern bool FreeLibrary(IntPtr module);
    public static byte[] Manifest(string file) {
        var module = LoadLibraryEx(file,IntPtr.Zero,2);
        if(module == IntPtr.Zero) throw new Exception("Cannot load resources");
        try {
            var info = FindResource(module,(IntPtr)1,(IntPtr)24);
            if(info == IntPtr.Zero) throw new Exception("Missing application manifest");
            var bytes = new byte[SizeofResource(module,info)];
            Marshal.Copy(LockResource(LoadResource(module,info)),bytes,0,bytes.Length);
            return bytes;
        } finally { FreeLibrary(module); }
    }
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
    # Retain Blood's DPI, UTF-8, long path and execution-level settings.
    $xml = [Text.Encoding]::UTF8.GetString([BbaResources]::Manifest($executable))
    if ($xml -notmatch 'Microsoft.Windows.Common-Controls') {
        $dependency = @"
  <dependency><dependentAssembly>
    <assemblyIdentity type="win32" name="Microsoft.Windows.Common-Controls" version="6.0.0.0" processorArchitecture="*" publicKeyToken="6595b64144ccf1df" language="*" />
  </dependentAssembly></dependency>
</assembly>
"@
        $xml = $xml.Replace('</assembly>', $dependency)
    }
    $manifest = [Text.Encoding]::UTF8.GetBytes($xml)
    # RT_RCDATA / 101 travels with the standalone executable. Preserve notices
    # for the entire upstream toolchain without assuming every package is linked.
    $parts = foreach ($file in 'LICENSE','notices/LICENSE','notices/THIRD-PARTY-NOTICES.md','notices/UNICODE-LICENSE.txt') {
        $body = [IO.File]::ReadAllText((Resolve-Path -LiteralPath $file))
        if ([string]::IsNullOrWhiteSpace($body)) { throw "Empty notice file $file" }
        "=== $file ===`r`n$body"
    }
    $notices = [Text.Encoding]::UTF8.GetBytes("Bloody Boy and Blood v0.0.19 license notices`r`n`r`n" + ($parts -join "`r`n`r`n"))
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
        if (![BbaResources]::UpdateResource($handle,24,1,1033,$manifest,$manifest.Length)) {throw 'Cannot embed visual styles manifest'}
        if (![BbaResources]::UpdateResource($handle,10,101,0,$notices,$notices.Length)) {throw 'Cannot embed license notices'}
        $discard=$false
    } finally {
        $writer.Dispose()
        if (![BbaResources]::EndUpdateResource($handle,$discard)) {throw 'Cannot finalize executable'}
    }
} finally { Pop-Location }
