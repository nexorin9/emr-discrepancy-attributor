import axios from 'axios';
import { Command } from 'commander';
import chalk from 'chalk';

export const exportCommand = new Command('export')
  .description('Export discrepancy records to Excel')
  .option('-o, --output <path>', 'Output file path', 'discrepancy_report.xlsx')
  .option('-d, --department <name>', 'Filter by department')
  .option('-t, --type <type>', 'Filter by discrepancy type')
  .action(async (options) => {
    try {
      const params = new URLSearchParams();
      if (options.department) params.append('department', options.department);
      if (options.type) params.append('type', options.type);
      params.append('output', options.output);

      const response = await axios.get(`http://localhost:8000/export?${params.toString()}`, {
        responseType: 'arraybuffer'
      });

      const fs = await import('fs');
      fs.writeFileSync(options.output, response.data);

      console.log(chalk.green(`Export saved to ${options.output}`));
    } catch (error: any) {
      console.error(chalk.red('Export failed:'), error.message);
      process.exit(1);
    }
  });