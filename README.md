# Warehouse Staffing Simulator

`Python · discrete-event simulation · NumPy · Matplotlib`

Orders must be picked and packed within 2 hours, and there is an evening rush. **What is the smallest team that keeps 95% of orders on time?**

![Demo](assets/demo.gif)

*The same shift with two teams. Staffing for average demand lets the queue run away in the evening.*

> The data is simulated so that anyone can run the project and check the answer.

## What I found

- **12 pickers and 7 packers** is the cheapest plan that meets the target, at ₹17,100 a shift.
- On 30 new days it gets **97.4% of orders out on time**. Its worst day is 79.6%.
- Staffing for average demand (10 pickers, 6 packers) manages only **61.9%**.
- **Removing just one picker** drops the result to 84.3%.

## Results

### Every plan tested

![Every plan tested](assets/1_staffing_grid.png)

All 88 combinations. The bottleneck moves: with 6 packers, adding pickers does nothing, because orders just wait at packing instead.

### Cost against service

![Cost against service](assets/2_cost_vs_service.png)

The curve is steep and then flat. Beyond the chosen plan, more workers buy very little.

### Inside one shift

![Inside one shift](assets/3_queues.png)

The average-demand plan has enough workers for a normal hour but never recovers from the peak.

## How it works

1. **Create demand.** About 1,195 orders a shift, arriving at random with an evening peak.
2. **Simulate.** An event queue tracks every order through picking, waiting and packing.
3. **Compare plans fairly.** Every plan faces the same six random days, so differences come from staffing alone.
4. **Confirm.** The winner is checked on 30 new days that were not used to choose it.

## Run it

Needs Python 3.11 or newer. It takes about a minute.

```bash
pip install -r requirements.txt
python run.py            # rebuilds every chart and result
python test_project.py   # runs the checks
```

## Checks

- A two-order example matches the answer worked out by hand
- No order finishes before it could, and none is lost
- Adding workers never makes service worse

## Limits and assumptions

- Demand, task times and the ₹900 wage are assumptions. Change them at the top of `run.py`.
- Workers do not take breaks, make mistakes or switch between jobs.
- The worst day falls below 95%, so a real site would want a standby worker.

## Files

| File | What it holds |
|---|---|
| `run.py` | Data, analysis and charts |
| `style.py` | Chart style |
| `test_project.py` | Automated checks |
| `assets/` | Charts and demo |
| `results/` | Tables and `metrics.json`, the source of every number above |
