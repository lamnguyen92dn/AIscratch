# Component Usage Guide

Quick reference for using the UI components in the AI Code Analyzer frontend.

## Import Components

```tsx
// Import individual components
import { Button, Card, Badge } from '@/components/ui'

// Or import specific components
import { Button } from '@/components/ui/Button'
```

## Base Components

### Button

```tsx
// Primary button (default)
<Button onClick={handleClick}>Submit</Button>

// Variants
<Button variant="primary">Primary</Button>
<Button variant="secondary">Secondary</Button>
<Button variant="danger">Delete</Button>
<Button variant="ghost">Cancel</Button>

// Sizes
<Button size="sm">Small</Button>
<Button size="md">Medium</Button>
<Button size="lg">Large</Button>

// States
<Button disabled>Disabled</Button>
<Button isLoading>Loading...</Button>
```

### Card

```tsx
// Simple card
<Card>
  <p>Content</p>
</Card>

// Card with sections
<Card>
  <CardHeader>
    <h2 className="text-xl font-bold">Title</h2>
  </CardHeader>
  <CardContent>
    <p>Main content goes here</p>
  </CardContent>
  <CardFooter>
    <Button>Action</Button>
  </CardFooter>
</Card>

// Custom padding and shadow
<Card padding="lg" shadow="md">
  <p>Large padding, medium shadow</p>
</Card>
```

### Badge

```tsx
// Severity badges
<Badge severity="critical">Critical</Badge>
<Badge severity="high">High</Badge>
<Badge severity="medium">Medium</Badge>
<Badge severity="low">Low</Badge>

// Status badges
<Badge severity="success">Success</Badge>
<Badge severity="warning">Warning</Badge>
<Badge severity="error">Error</Badge>
<Badge severity="info">Info</Badge>

// Outline variant
<Badge variant="outline" severity="critical">Outline</Badge>

// Sizes
<Badge size="sm">Small</Badge>
<Badge size="md">Medium</Badge>
<Badge size="lg">Large</Badge>
```

### Input

```tsx
// Basic input
<Input placeholder="Enter text" />

// With label
<Input label="Username" placeholder="Enter username" />

// With helper text
<Input 
  label="Email"
  helperText="We'll never share your email"
  type="email"
/>

// With error
<Input 
  label="Password"
  error="Password is required"
  type="password"
/>

// With icons
<Input 
  leftIcon={<SearchIcon />}
  placeholder="Search..."
/>

<Input 
  rightIcon={<CheckIcon />}
  placeholder="Validated input"
/>

// Controlled input
const [value, setValue] = useState('')
<Input 
  value={value}
  onChange={(e) => setValue(e.target.value)}
/>
```

### Select

```tsx
const options = [
  { value: 'python', label: 'Python' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'typescript', label: 'TypeScript' }
]

// Basic select
<Select options={options} />

// With label and placeholder
<Select 
  label="Language"
  placeholder="Select a language"
  options={options}
/>

// With error
<Select 
  label="Language"
  error="Please select a language"
  options={options}
/>

// Controlled select
const [language, setLanguage] = useState('')
<Select 
  options={options}
  value={language}
  onChange={setLanguage}
/>
```

### Toggle

```tsx
// Basic toggle
<Toggle />

// With label
<Toggle label="Enable notifications" />

// Controlled toggle
const [enabled, setEnabled] = useState(false)
<Toggle 
  checked={enabled}
  onChange={setEnabled}
  label="Enable feature"
/>

// Sizes
<Toggle size="sm" label="Small" />
<Toggle size="md" label="Medium" />
<Toggle size="lg" label="Large" />

// Disabled
<Toggle disabled label="Disabled" />
```

### Slider

```tsx
// Basic slider
<Slider value={50} onChange={setValue} />

// With label
<Slider 
  label="Confidence Threshold"
  value={threshold}
  onChange={setThreshold}
/>

// Custom range
<Slider 
  min={0}
  max={1}
  step={0.1}
  value={0.5}
  onChange={setValue}
/>

// Hide value
<Slider 
  value={50}
  showValue={false}
  onChange={setValue}
/>
```

### ProgressBar

```tsx
// Basic progress bar
<ProgressBar progress={75} />

// With label
<ProgressBar 
  progress={progress}
  label="Analyzing..."
/>

// Colors
<ProgressBar progress={50} color="blue" />
<ProgressBar progress={75} color="green" />
<ProgressBar progress={90} color="yellow" />
<ProgressBar progress={100} color="red" />

// Sizes
<ProgressBar progress={50} size="sm" />
<ProgressBar progress={50} size="md" />
<ProgressBar progress={50} size="lg" />

// Animated
<ProgressBar progress={50} animated />

// Hide percentage
<ProgressBar progress={50} showPercentage={false} />
```

### Spinner

```tsx
// Basic spinner
<Spinner />

// With label
<Spinner label="Loading..." />

// Sizes
<Spinner size="sm" />
<Spinner size="md" />
<Spinner size="lg" />
<Spinner size="xl" />

// Colors
<Spinner color="blue" />
<Spinner color="white" />
<Spinner color="gray" />
```

## Layout Components

### Layout

```tsx
import { Layout, Header, Sidebar } from '@/components/ui'

<Layout
  header={
    <Header 
      title="AI Code Analyzer"
      logo={<Logo />}
      actions={<Button>Settings</Button>}
    />
  }
  sidebar={
    <Sidebar>
      <SidebarItem label="Dashboard" active />
      <SidebarItem label="Projects" />
      <SidebarItem label="Settings" />
    </Sidebar>
  }
>
  {/* Main content */}
  <div className="p-8">
    <h1>Page Content</h1>
  </div>
</Layout>
```

### Header

```tsx
<Header 
  title="AI Code Analyzer"
  logo={<img src="/logo.png" alt="Logo" />}
  navigation={
    <Navigation items={[
      { label: 'Home', href: '/', active: true },
      { label: 'Projects', href: '/projects' }
    ]} />
  }
  actions={
    <>
      <Button variant="ghost">Help</Button>
      <Button>Settings</Button>
    </>
  }
/>
```

### Sidebar

```tsx
<Sidebar
  header={<h2 className="font-bold">Menu</h2>}
  footer={<p className="text-sm">v1.0.0</p>}
>
  <SidebarGroup title="Main">
    <SidebarItem 
      icon={<HomeIcon />}
      label="Dashboard"
      active
    />
    <SidebarItem 
      icon={<ProjectIcon />}
      label="Projects"
      badge={<Badge size="sm">5</Badge>}
    />
  </SidebarGroup>
  
  <SidebarGroup title="Settings">
    <SidebarItem 
      icon={<SettingsIcon />}
      label="Settings"
    />
  </SidebarGroup>
</Sidebar>
```

### Navigation

```tsx
// Horizontal navigation (default)
<Navigation items={[
  { label: 'Home', href: '/', active: true },
  { label: 'Projects', href: '/projects' },
  { label: 'Settings', href: '/settings' }
]} />

// Vertical navigation
<Navigation 
  orientation="vertical"
  items={[
    { label: 'Dashboard', onClick: handleDashboard, active: true },
    { label: 'Projects', onClick: handleProjects }
  ]}
/>

// With icons and badges
<Navigation items={[
  { 
    label: 'Notifications', 
    icon: <BellIcon />,
    badge: <Badge size="sm">3</Badge>
  }
]} />
```

### Breadcrumb

```tsx
<Breadcrumb items={[
  { label: 'Home', href: '/' },
  { label: 'Projects', href: '/projects' },
  { label: 'Current Project' }
]} />

// Custom separator
<Breadcrumb 
  separator=">"
  items={[
    { label: 'Home', onClick: goHome },
    { label: 'Current' }
  ]}
/>
```

## Common Patterns

### Form with Validation

```tsx
const [formData, setFormData] = useState({ name: '', email: '' })
const [errors, setErrors] = useState({})

<form onSubmit={handleSubmit}>
  <Input 
    label="Name"
    value={formData.name}
    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
    error={errors.name}
  />
  
  <Input 
    label="Email"
    type="email"
    value={formData.email}
    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
    error={errors.email}
  />
  
  <Button type="submit">Submit</Button>
</form>
```

### Loading State

```tsx
const [isLoading, setIsLoading] = useState(false)

{isLoading ? (
  <div className="flex justify-center">
    <Spinner label="Loading data..." />
  </div>
) : (
  <Card>
    {/* Content */}
  </Card>
)}
```

### Status Display

```tsx
<div className="flex items-center gap-2">
  <Badge severity={getSeverity(error)}>
    {error.severity}
  </Badge>
  <span>{error.message}</span>
</div>
```

### Settings Panel

```tsx
<Card>
  <CardHeader>
    <h2>Settings</h2>
  </CardHeader>
  <CardContent>
    <div className="space-y-4">
      <Toggle 
        label="Enable notifications"
        checked={settings.notifications}
        onChange={(checked) => updateSettings({ notifications: checked })}
      />
      
      <Slider 
        label="Confidence Threshold"
        min={0}
        max={1}
        step={0.1}
        value={settings.threshold}
        onChange={(value) => updateSettings({ threshold: value })}
      />
      
      <Select 
        label="Default Language"
        options={languageOptions}
        value={settings.language}
        onChange={(value) => updateSettings({ language: value })}
      />
    </div>
  </CardContent>
  <CardFooter>
    <Button onClick={saveSettings}>Save Changes</Button>
  </CardFooter>
</Card>
```

## Styling Tips

### Custom Styling

All components accept a `className` prop for custom styling:

```tsx
<Button className="w-full mt-4">
  Full Width Button
</Button>

<Card className="hover:shadow-lg transition-shadow">
  Hover Effect Card
</Card>
```

### Responsive Design

Use Tailwind's responsive prefixes:

```tsx
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
  <Card>Card 1</Card>
  <Card>Card 2</Card>
  <Card>Card 3</Card>
</div>
```

### Spacing

Use Tailwind spacing utilities:

```tsx
<div className="space-y-4">
  <Input label="Field 1" />
  <Input label="Field 2" />
  <Input label="Field 3" />
</div>
```

## Accessibility

All components include proper ARIA attributes and keyboard support:

- Buttons are keyboard accessible
- Form inputs have proper labels
- Progress bars have ARIA attributes
- Toggle switches have role="switch"
- Focus states are visible

## TypeScript Support

All components are fully typed:

```tsx
import type { ButtonProps, CardProps } from '@/components/ui'

const MyButton: React.FC<ButtonProps> = (props) => {
  return <Button {...props} />
}
```
