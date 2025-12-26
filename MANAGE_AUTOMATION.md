# Managing the Automation

## 1. How to Stop the Automation

To stop the script from running automatically:

1.  Open your terminal.
2.  Type `crontab -e` and press Enter.
3.  You will see a line that looks like this:
    ```bash
    0 13 * * * cd /Users/ramses.salazar/Downloads/import_from_shell && ...
    ```
4.  **To Delete:** Simply delete that entire line.
5.  **To Pause:** Add a `#` at the very beginning of the line (this "comments it out").
    ```bash
    # 0 8 * * * cd /Users/ramses.salazar/Downloads/import_from_shell && ...
    ```
6.  Save and exit:
    *   Press `Esc`.
    *   Type `:wq` and press Enter.

## 2. How to Change the Schedule (Cadence)

The first two numbers in the line control the time:

```bash
# Minute  Hour  Day  Month  DayOfWeek
  0       8     *    *      *
```

### Common Schedules:

*   **Run at 8:00 AM daily:**
    `0 8 * * *`
*   **Run at 9:30 AM daily:**
    `30 9 * * *`
*   **Run at 6:00 PM (18:00) daily:**
    `0 18 * * *`
*   **Run only on Weekdays (Mon-Fri) at 8 AM:**
    `0 8 * * 1-5`

To change it, just run `crontab -e` and edit those numbers.

## 3. Troubleshooting

If it doesn't seem to be working, check the logs. The current setup writes output to a log file.

Run this to see the last run's output:
```bash
cat automation.log
```



