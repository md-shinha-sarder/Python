import os
import string
import shutil

def format_size(size):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"

categories = {
    'Docs': {'.pdf', '.doc', '.docx', '.txt', '.xls', '.xlsx', '.ppt', '.pptx', '.csv'},
    'Video': {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv'},
    'Progs': {'.exe', '.msi', '.bat', '.sh', '.bin', '.cmd'},
    'Pics': {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp'},
    'Sounds': {'.mp3', '.wav', '.aac', '.flac', '.ogg', '.m4a'}
}

def scan_directory(path, stats_dict):
    try:
        with os.scandir(path) as it:
            for entry in it:
                if entry.is_symlink():
                    continue
                if entry.is_file():
                    try:
                        size = entry.stat().st_size
                        if 'desktop' in path.lower():
                            stats_dict['Desk'] += size
                            continue
                        
                        ext = os.path.splitext(entry.name)[1].lower()
                        categorized = False
                        for cat, exts in categories.items():
                            if ext in exts:
                                stats_dict[cat] += size
                                categorized = True
                                break
                        if not categorized:
                            stats_dict['Others'] += size
                    except OSError:
                        pass
                elif entry.is_dir():
                    scan_directory(entry.path, stats_dict)
    except OSError:
        pass

def main():
    drives = [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")] if os.name == 'nt' else ['/']
    all_data = {}
    
    file_keys = ['Docs', 'Video', 'Progs', 'Pics', 'Sounds', 'Desk', 'Others']

    for drive in drives:
        try:
            usage = shutil.disk_usage(drive)
            all_data[drive] = {
                'Total': usage.total,
                'Used': usage.used,
                'Free': usage.free,
                'Files': {k: 0 for k in file_keys}
            }
            scan_directory(drive, all_data[drive]['Files'])
        except OSError:
            continue

    h = f"{'Drive':<6} | {'Total':<10} | {'Used':<10} | {'Free':<10} | {'Docs':<10} | {'Video':<10} | {'Progs':<10} | {'Pics':<10} | {'Sounds':<10} | {'Desk':<10} | {'Others':<10}"
    print("=" * len(h))
    print(h)
    print("=" * len(h))
    
    g_total = g_used = g_free = 0
    g_files = {k: 0 for k in file_keys}
    
    for drive, data in all_data.items():
        g_total += data['Total']
        g_used += data['Used']
        g_free += data['Free']
        
        f = data['Files']
        for k in file_keys:
            g_files[k] += f[k]
            
        row = f"{drive:<6} | {format_size(data['Total']):<10} | {format_size(data['Used']):<10} | {format_size(data['Free']):<10} | {format_size(f['Docs']):<10} | {format_size(f['Video']):<10} | {format_size(f['Progs']):<10} | {format_size(f['Pics']):<10} | {format_size(f['Sounds']):<10} | {format_size(f['Desk']):<10} | {format_size(f['Others']):<10}"
        print(row)
        print("-" * len(h))
        
    g_row = f"{'ALL':<6} | {format_size(g_total):<10} | {format_size(g_used):<10} | {format_size(g_free):<10} | {format_size(g_files['Docs']):<10} | {format_size(g_files['Video']):<10} | {format_size(g_files['Progs']):<10} | {format_size(g_files['Pics']):<10} | {format_size(g_files['Sounds']):<10} | {format_size(g_files['Desk']):<10} | {format_size(g_files['Others']):<10}"
    print("=" * len(h))
    print(g_row)
    print("=" * len(h))

if __name__ == "__main__":
    main()