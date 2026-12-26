# Build a multiresolution ICO from the original transparent ImageGen asset.
Add-Type -AssemblyName System.Drawing
$source=[Drawing.Image]::FromFile((Resolve-Path "$PSScriptRoot/../assets/icon.png"))
$sizes=16,20,24,32,40,48,64,96,128,256
$stream=[IO.File]::Create("$PSScriptRoot/../assets/bba.ico")
$writer=[IO.BinaryWriter]::new($stream)
try {
    $writer.Write([uint16]0)
    $writer.Write([uint16]1)
    $writer.Write([uint16]$sizes.Count)
    $offset=6+16*$sizes.Count
    $images=foreach($size in $sizes) {
        $bitmap=[Drawing.Bitmap]::new($size,$size)
        $g=[Drawing.Graphics]::FromImage($bitmap)
        $g.InterpolationMode='HighQualityBicubic'
        $g.PixelOffsetMode='HighQuality'
        $g.DrawImage($source,0,0,$size,$size)
        $png=[IO.MemoryStream]::new()
        $bitmap.Save($png,[Drawing.Imaging.ImageFormat]::Png)
        $writer.Write([byte]($size%256))
        $writer.Write([byte]($size%256))
        $writer.Write([uint16]0)
        $writer.Write([uint16]1)
        $writer.Write([uint16]32)
        $writer.Write([int]$png.Length)
        $writer.Write([int]$offset)
        $offset+=$png.Length
        ,$png.ToArray()
        $png.Dispose()
        $g.Dispose()
        $bitmap.Dispose()
    }
    foreach($bytes in $images){$writer.Write([byte[]]$bytes)}
} finally {
    $writer.Dispose()
    $source.Dispose()
}
