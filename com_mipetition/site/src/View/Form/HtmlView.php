<?php
/**
 * @package     Joomla.Site
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Site\View\Form;

\defined('_JEXEC') or die;

use Joomla\CMS\MVC\View\HtmlView as BaseHtmlView;

/**
 * Front-end view to display the petition form.
 */
class HtmlView extends BaseHtmlView
{
    protected $recipients;

    public function display($tpl = null)
    {
        $model = $this->getModel();
        $this->recipients = $model->getRecipients();
        parent::display($tpl);
    }
}
